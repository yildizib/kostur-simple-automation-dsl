# Samples

Every folder comes with its own data and runs by itself. From the project root:

```
.venv/bin/kostur explain samples/basics/debt-report.task
.venv/bin/kostur try   samples/basics/debt-report.task
```

`try` changes nothing. `run` writes files. Tasks that use `Import email` do not send e-mail; they take your approval and add a draft to the file `outbox.csv`. `real-sending.task`, which uses `Import smtp`, really sends.

| Folder | Task | What it shows |
|---|---|---|
| `basics` | `debt-report.task` | filter, total, sort, save |
| | `payment-status.task` | `Count` and `Show`; writes no file |
| | `low-stock.task` | csv, empty cells, codes that begin with zero |
| | `stock-value.task` | `Remove`, multiplication, writing the regional format openly with `Import tr` |
| `report` | `representative-report.task` | combining two files with `Match` |
| | `urgency.task` | `Add`, `Choose`, naming a table and returning to it |
| `email` | `reminder.task` | one e-mail for every invoice, once |
| | `item-list.task` | one e-mail per customer listing all their unpaid invoices, with `Join` |
| | `weekly-collection.task` | report and e-mail together; at most once a week |
| | `real-sending.task` | the same reminder, really sent with `Import smtp` (needs settings) |
| `library` | `very-late.task` | writing and using your own `Step` (`lib/collection.lib`) |
| | `summary-list.task` | a library that uses another library (`lib/report.lib`) |
| `privacy` | `masked-list.task` | taking personal data out with `Mask` and `Only` |
| | `hide-phone.task` | hiding a pattern behind a step with a meaningful name (`lib/hide.lib`) |
| `region` | `us-orders.task` | US number and date format, csv with commas (`Import en-us`) |

## Trying them all at once

```
.venv/bin/pytest tests/test_samples.py
```

All the samples are checked, tried and run in a temporary folder; the screen output and the written files are compared with those in `tests/expected/`.
The date always counts as 31.12.2026, and no e-mail is sent. Every core verb and every ready library must appear in at least one sample.

If you changed something in the language on purpose, or added a new sample, renew the expected results and **read the difference**:

```
KOSTUR_UPDATE=1 .venv/bin/pytest tests/test_samples.py
git diff tests/expected
```

## Approving later

```
.venv/bin/kostur prepare     samples/email/weekly-collection.task
.venv/bin/kostur pending samples/email
.venv/bin/kostur approve      samples/email/weekly-collection.task
```

`kostur schedule` has the same preparation done at the time on the `When` line. The preparation sends no e-mail; details in [overview.md](../docs/language/overview.md), section 9.

## Real sending

1. Copy the file `samples/email/email.toml.example` into the same folder under the name `email.toml` and write your own server. This file does not go into git.
2. Add the password to the Keychain; the command asks for the password and does not show it on the screen:
   `security add-generic-password -s kostur-smtp.example.com -a rapor@example.com -w`
   (write the value of `server` after `kostur-` and the value of `user` after `-a`.)
3. First `try`, then `run`. The approval question says `real sending`.

The sample addresses are not real; to try it, write your own address into `customers.xlsx`.

The invoice dates were prepared for 31.12.2026; if you try on another day, the count of late ones changes.
