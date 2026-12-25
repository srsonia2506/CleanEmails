"""Review local email exports without opening a mailbox account."""

import argparse
from dataclasses import dataclass
from datetime import timezone
from email import policy
from email.parser import BytesHeaderParser
from email.utils import parsedate_to_datetime
from pathlib import Path
import re
import sys
import unicodedata


@dataclass
class Preview:
    source: str
    date: str
    sender: str
    subject: str
    size: int
    signal: str


def safe_text(value):
    # Strip terminal controls and directional overrides from untrusted headers.
    return " ".join("".join(
        " " if unicodedata.category(c).startswith("C") else c
        for c in str(value)
    ).split())


def preview(source, headers, size):
    mail = BytesHeaderParser(policy=policy.default).parsebytes(headers)
    date = ""
    try:
        stamp = parsedate_to_datetime(str(mail.get("Date", "")))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=timezone.utc)
        date = stamp.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        pass

    subject = safe_text(mail.get("Subject", "")) or "(no subject)"
    sender = safe_text(mail.get("From", "")) or "(unknown sender)"
    signal = ""
    labels = str(mail.get("X-Gmail-Labels", ""))
    if re.search(r"\bpromotions\b", labels, re.I):
        signal = "Promotions label"
    elif re.search(r"\b(sale|discount|special offer|promo code)\b|\d+%\s*off\b", subject, re.I):
        signal = "offer in subject"
    elif "List-Unsubscribe" in mail:
        signal = "mailing list"
    return Preview(source, date, sender, subject, size, signal)


def read_export(path):
    mbox = path.suffix.lower() == ".mbox"
    if not mbox and path.suffix.lower() != ".eml":
        raise ValueError("expected an .eml or .mbox file")
    with path.open("rb") as stream:
        if mbox and not stream.readline(65536).startswith(b"From "):
            raise ValueError("missing MBOX envelope")
        number = 1
        while True:
            start = stream.tell()
            headers = bytearray()
            while True:
                line = stream.readline(65537)
                if not line or line in (b"\n", b"\r\n"):
                    break
                headers.extend(line)
                if len(headers) > 65536:
                    raise ValueError("message headers exceed 64 KiB")
            if b":" not in headers:
                raise ValueError("missing message headers")

            # EML bodies can be skipped entirely. Scan MBOX bodies in bounded
            # chunks and recognize envelopes only at the start of a line.
            if mbox:
                at_start = True
                while True:
                    end = stream.tell()
                    line = stream.readline(65536)
                    if not line or (at_start and line.startswith(b"From ")):
                        break
                    at_start = line.endswith(b"\n")
            else:
                end = stream.seek(0, 2)
            yield preview(f"{path.name} #{number}", headers, end - start)
            if not mbox or not line:
                break
            number += 1


def demo():
    for name, date, subject, size in [
        ("Gmail", "12 Mar 2012", "Family reunion", 3270),
        ("Yahoo", "10 Jun 2020", "Summer sale", 94560),
        ("Gmail", "05 May 2022", "Holiday photos", 9200120),
    ]:
        headers = f"From: demo@example.invalid\nDate: {date} 12:00:00 +0000\nSubject: {subject}\n"
        yield preview(name, headers.encode(), size)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*", help="local .mbox or .eml exports")
    parser.add_argument("--demo", action="store_true", help="use synthetic mail")
    parser.add_argument("--sort", choices=["oldest", "largest"], default="oldest")
    parser.add_argument("--ads", action="store_true", help="only possible promotions")
    parser.add_argument("--limit", type=int, default=25, help="rows to show (0 for all)")
    args = parser.parse_args()
    if args.demo == bool(args.files):
        parser.error("choose --demo or supply export files")
    if args.limit < 0:
        parser.error("--limit must be nonnegative")

    rows = list(demo()) if args.demo else []
    errors = 0
    for path in args.files:
        try:
            batch = list(read_export(path))
        except (OSError, ValueError, IndexError, RecursionError) as exc:
            errors += 1
            print(f"Skipped {safe_text(path.name)} ({type(exc).__name__})", file=sys.stderr)
        else:
            rows.extend(batch)

    if args.ads:
        rows = [row for row in rows if row.signal]
    if args.sort == "largest":
        rows.sort(key=lambda row: -row.size)
    else:
        rows.sort(key=lambda row: row.date or "unknown")

    shown = rows[:args.limit or None]
    print(f"Showing {len(shown)} of {len(rows)} matches | {sum(r.size for r in rows):,} bytes matched")
    for row in shown:
        print(f"\n{row.date or 'Unknown date'}  |  {row.size:,} bytes  |  {safe_text(row.source)}")
        print(f"  {row.subject}  —  {row.sender}")
        if row.signal:
            print(f"  Possible ad ({row.signal})")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
