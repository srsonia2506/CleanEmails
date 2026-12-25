# CleanEmails

Review Gmail and Yahoo mail offline before deciding what to clean up in your mail client.
Use Python 3.10+ in a private terminal. There are no packages to install.

```sh
python3 cleanemails.py --demo
python3 cleanemails.py --demo --ads
python3 cleanemails.py --demo --sort largest --limit 1
```

## Review an export

Keep exports outside this repository. On your own computer, extract the Mail
MBOX from a Gmail Takeout archive, or save messages as individual EML files
from a desktop mail client that already holds your Yahoo or Gmail messages.
Use original message files, not printed PDFs. Replace these paths with yours.

```sh
python3 cleanemails.py ~/Mail/Gmail.mbox ~/Mail/Yahoo/*.eml
python3 cleanemails.py ~/Mail/Gmail.mbox --ads --sort largest
python3 cleanemails.py ~/Mail/Yahoo/*.eml --sort largest --limit 0
```

- Default order is oldest first by message Date converted to UTC. Missing
  time zones are treated as UTC. Unknown dates appear last.
- Largest first uses exported bytes including encoded attachments, excluding
  MBOX envelope lines. Provider quota usage can differ. Overlapping files
  count duplicates. Totals cover all matches, even beyond the default 25 rows.
- Possible ads show the first matching clue from Gmail labels, English
  subject phrases or a list unsubscribe header. A newsletter can be useful,
  and some ads have none of these clues. Check the sender and subject.
- Find the original by sender, subject and date in your mail client. The
  number after the filename is its position in the export, starting at 1.

The command opens files read-only, uses no network or credentials, never
follows links and cannot delete mail. Terminal history or logs may retain
paths and previews. Keep those private. No message body is displayed.

Use standard MBOX with escaped body lines beginning with `From `. Unescaped
lines can be mistaken for new messages. Each message needs headers within
64 KiB. The tool keeps metadata in memory and scans MBOX bodies in chunks.
If a file fails to load, the command reports it on stderr, displays matches
from other files and exits with code 1.

## Tests

Run `python3 -m unittest -v` from this directory. Tests invoke the CLI with
temporary synthetic messages and need no mail account.
