# Samples

Every folder comes with its own data and runs by itself. From the project root:

```
.venv/bin/kostur acikla samples/temel/borc-raporu.task
.venv/bin/kostur dene   samples/temel/borc-raporu.task
```

`dene` changes nothing. `calistir` writes files. Tasks that use `Import email` do not send e-mail; they take your approval and add a draft to the file `giden.csv`. `gercek-gonderim.task`, which uses `Import smtp`, really sends.

| Folder | Task | What it shows |
|---|---|---|
| `temel` | `borc-raporu.task` | filter, total, sort, save |
| | `odeme-durumu.task` | `Count` and `Show`; writes no file |
| | `azalan-stok.task` | csv, empty cells, codes that begin with zero |
| | `stok-degeri.task` | `Remove`, multiplication, writing the regional format openly with `Import tr` |
| `rapor` | `temsilci-raporu.task` | combining two files with `Match` |
| | `aciliyet.task` | `Add`, `Choose`, naming a table and returning to it |
| `eposta` | `hatirlatma.task` | one e-mail for every invoice, once |
| | `kalem-listesi.task` | one e-mail per customer listing all their unpaid invoices, with `Join` |
| | `haftalik-tahsilat.task` | report and e-mail together; at most once a week |
| | `gercek-gonderim.task` | the same reminder, really sent with `Import smtp` (needs settings) |
| `kutuphane` | `cok-gecikenler.task` | writing and using your own `Step` (`lib/tahsilat.lib`) |
| | `ozet-liste.task` | a library that uses another library (`lib/rapor.lib`) |
| `gizlilik` | `maskeli-liste.task` | taking personal data out with `Mask` and `Only` |
| | `telefon-gizle.task` | hiding a pattern behind a step with a meaningful name (`lib/gizle.lib`) |
| `bolge` | `abd-siparisleri.task` | US number and date format, csv with commas (`Import en-us`) |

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
.venv/bin/kostur hazirla     samples/eposta/haftalik-tahsilat.task
.venv/bin/kostur bekleyenler samples/eposta
.venv/bin/kostur onayla      samples/eposta/haftalik-tahsilat.task
```

`kostur zamanla` has the same preparation done at the time on the `When` line. The preparation sends no e-mail; details in [tanim.md](../docs/dil/tanim.md), section 9.

## Real sending

1. Copy the file `samples/eposta/eposta.toml.ornek` into the same folder under the name `eposta.toml` and write your own server. This file does not go into git.
2. Add the password to the Keychain; the command asks for the password and does not show it on the screen:
   `security add-generic-password -s kostur-smtp.example.com -a rapor@example.com -w`
   (write the value of `sunucu` after `kostur-` and the value of `kullanici` after `-a`.)
3. First `dene`, then `calistir`. The approval question says `gerçek gönderim` (real sending).

The sample addresses are not real; to try it, write your own address into `musteriler.xlsx`.

The invoice dates were prepared for 31.12.2026; if you try on another day, the count of late ones changes.
