# Samples

There are two sets with the same tasks. `en/` is written wholly in English: file names, column names, data, messages and names in the tasks;
it uses the American format (`Import en-us`). `tr/` is the same set written wholly in Turkish, with the Turkish format (`Import tr`); it shows that
a task may name its files, columns and messages in Turkish. The keywords, settings and commands stay English in both.
The tables below describe the English set; the [Turkish set](#the-turkish-set) is listed at the end.

Every folder comes with its own data and runs by itself; only the tasks of `company` build on each other. From the project root:

```
.venv/bin/kostur explain samples/en/basics/debt-report.task
.venv/bin/kostur try   samples/en/basics/debt-report.task
```

`try` changes nothing. `run` writes files. Tasks with `Draft email` send nothing; they show the e-mails or write them to a file. `real-sending.task`, `weekly-collection.task`, `open-total.task`, `weekly-follow-up.task` and `6-month-report.task`, which use `Send email`, really send, after your approval. So does `team-report.task`, but it asks only the first time, after a change and about a new address.

| Folder | Task | What it shows |
|---|---|---|
| `basics` | `debt-report.task` | filter, total, sort, save |
| | `payment-status.task` | `Count` and `Show`; writes no file |
| | `low-stock.task` | csv, empty cells, codes that begin with zero |
| | `stock-value.task` | `Remove`, multiplication, writing the regional format openly with `Import en-us` |
| `report` | `representative-report.task` | combining two files with `Match`; `as input` and `as output` in `Use` |
| | `urgency.task` | `Add`, `Choose`, naming a table and returning to it |
| | `call-first.task` | `and` and `or` with parentheses, `at least`, `at most`, `is none of` |
| | `last-month.task` | the periods `in last month` and `in next 14 days`, every month; the notice about a row with an empty cell |
| | `largest-and-last.task` | `Keep 3 highest`, `Keep latest ... per`, `Keep first per` |
| | `averages.task` | `Average ... as`, and `Total` and `Count` of the whole table without `by`; the notice about empty cells |
| | `customer-summary.task` | `Summarize` with five results for each customer, `Fill` before it |
| | `reminder-dates.task` | `Fill`, numbers in `Choose`, `month of`, a date minus `3 days` |
| | `late-this-month.task` | `last day of this month` in a calculation and in a condition, `last day of last month` |
| | `underpaid.task` | comparing two columns of the same row: `under`, `after`, `is [column]` |
| | `sales-by-year.task` | `year of`, adding two columns, `average`, `lowest` and `earliest` in `Summarize` |
| | `recent-sales.task` | the periods `last week`, `this month` and `last 90 days`, `is not [column]`, `contains`, every Monday; a `Use` line that goes on in the next line |
| | `record-sales.task` | `Keep highest`, `Keep earliest`, `Keep lowest`; `last year`, `until`, `is not`, a division, `rounded to` |
| | `branch-totals.task` | `Open` with two files as one table, a csv and an Excel file whose columns are in another order; `file name as` |
| | `monthly-sales.task` | `Open every .xlsx in` a folder with one file for each month; `Use` with `every` |
| `email` | `reminder.task` | one e-mail for every invoice, as drafts in the file `drafts.xlsx` |
| | `item-list.task` | one e-mail per customer listing all their unpaid invoices, with `Join`; the drafts are shown on the screen |
| | `weekly-collection.task` | report and real e-mail together (needs settings); at most once a week; the report of last week moves to the folder `old` |
| | `open-total.task` | one e-mail to the same address every Friday, with `every time`; one row made with `Summarize` (needs settings) |
| | `real-sending.task` | the reminder, really sent with `Send email` (needs settings) |
| `library` | `very-late.task` | writing and using your own `Step` (`lib/collection.lib`) |
| | `summary-list.task` | a library that uses another library (`lib/report.lib`) |
| | `sales-shares.task` | the same `Step` twice; the columns and tables that it makes for itself stay inside it (`lib/share.lib`) |
| `office` | `branch-report.task` | a monthly report of medium size: one file for each branch, two result files, and the share of each branch and of its best product group; the library uses one of its own steps in the other (`lib/share.lib`) |
| | `order-proposal.task` | a proposal of what to order, of medium size: stock and rules in two files, an urgency, a total for each supplier; a library with a `yes/no` parameter (`lib/stock.lib`) |
| | `weekly-follow-up.task` | a large task in five numbered parts: what is open after the payments, how late it is, a list, a line for each representative, one e-mail for each customer after approval; two libraries, one with a `date` parameter (`lib/balance.lib`, `lib/delay.lib`); the approval screen warns about an unknown customer and a missing address |
| `company` | `1-sales.task` | the month end of a company, first task: the sales of six branches in one table, with price and cost from the list of products; writes the file that later tasks read (`lib/sales.lib`, `lib/share.lib`) |
| | `2-payments.task` | payments in parts against 1,400 invoices, and the state of each invoice |
| | `3-overdue.task` | reads what `2-payments.task` wrote: customers with overdue invoices and what to do next; a library that uses another one (`lib/closing.lib`, `lib/balance.lib`) |
| | `4-products.task` | three files from one table: the profit of each product, the weak ones, and the part of each group |
| | `5-targets.task` | representatives and branches against their targets, and the bonus; who sold nothing is in the list too (`lib/target.lib`) |
| | `6-month-report.task` | puts the results of three earlier tasks side by side and sends each branch manager their own numbers after approval (needs settings) |
| `privacy` | `masked-list.task` | taking personal data out with `Mask` and `Only`; `replacing old`, so that no copy is kept |
| | `hide-phone.task` | hiding a pattern behind a step with a meaningful name (`lib/hide.lib`) |
| `region` | `us-orders.task` | US number and date format, csv with commas (`Import en-us`) |

## The data of a company

`company/` holds the data of an invented company with six branches: three months of sales (one file for each branch in `sales/`, more than 7,000 rows in all), 1,400 invoices, their
payments, customers, products, and the targets of the representatives. Like data from real work it has empty cells, words written in different ways, equal amounts and payments that fall a little short.
Nobody in it exists, and every address ends in `example.com`. The script `make_company.py` writes it, always with the same contents:

```
.venv/bin/python samples/make_company.py
```

Its [six tasks](en/company/README.md) are the month end of the company, and run in the order of their numbers, because a task reads what an earlier one has written. A task that starts too early stops and names the file that is missing.
The data ends on 31 December 2026 and the tasks look at `last month`, so their results in `tests/expected/` are those of 1 January 2027; later in that month the sales stay the same and the delays grow.

Every row that the six tasks write, in both sets, is compared with a separate calculation, `tests/company_calculation.py`, which uses nothing of Koştur:

```
.venv/bin/pytest tests/test_epic_e13.py
```

## Trying them all at once

```
.venv/bin/pytest tests/test_samples.py
```

All the samples are checked, tried and run in a temporary folder; the screen output and the written files are compared with those in `tests/expected/en/` and `tests/expected/tr/`.
The date always counts as 31.12.2026, for the tasks of `company` as 01.01.2027, and no e-mail is sent. Of a written file with more than 200 rows the first 20 are kept, with the number of rows and the totals. Every core verb and every ready library must appear in at least one sample.

If you changed something in the language on purpose, or added a new sample, renew the expected results and **read the difference**:

```
KOSTUR_UPDATE=1 .venv/bin/pytest tests/test_samples.py
git diff tests/expected
```

## Approving later

```
.venv/bin/kostur prepare     samples/en/email/weekly-collection.task
.venv/bin/kostur pending samples/en/email
.venv/bin/kostur approve      samples/en/email/weekly-collection.task
```

`kostur schedule` has the same preparation done at the time on the `When` line. The preparation sends no e-mail; `approve` really sends and needs the settings below; details in [overview.md](../docs/language/overview.md), section 9.

## Real sending

1. Copy the file `samples/en/email/email.toml.example` into the same folder under the name `email.toml` and write your own server. This file does not go into git.
2. Add the password to the Keychain; the command asks for the password and does not show it on the screen:
   `security add-generic-password -s kostur-smtp.example.com -a report@example.com -w`
   (write the value of `server` after `kostur-` and the value of `user` after `-a`.)
3. First `try`, then `run`. The approval question says `real sending`.

The sample addresses are not real; to try it, write your own address into `customers.xlsx`.

The invoice dates were prepared for 31.12.2026; if you try on another day, the count of late ones changes.

## The Turkish set

`samples/tr/` has a folder and a task for every one above. The names are mixed on purpose: some have Turkish letters, some do not.
Step and field names of a library stay ASCII (K107), so the library steps there are `Gecikmis`, `Tahsil`, `Pay` and `TelefonuGizle`.

| Folder | Task | English twin |
|---|---|---|
| `temel` | `borç-raporu.task` | `debt-report.task` |
| | `ödeme-durumu.task` | `payment-status.task` |
| | `az-stok.task` | `low-stock.task` |
| | `stok-değeri.task` | `stock-value.task` |
| `rapor` | `temsilci-raporu.task` | `representative-report.task` |
| | `aciliyet.task` | `urgency.task` |
| | `önce-aranacaklar.task` | `call-first.task` |
| | `geçen-ay.task` | `last-month.task` |
| | `en-büyük-ve-son.task` | `largest-and-last.task` |
| | `ortalamalar.task` | `averages.task` |
| | `müşteri-özeti.task` | `customer-summary.task` |
| | `hatırlatma-günleri.task` | `reminder-dates.task` |
| | `ay-sonu-gecikenler.task` | `late-this-month.task` |
| | `eksik-ödenenler.task` | `underpaid.task` |
| | `yıllara-göre-satışlar.task` | `sales-by-year.task` |
| | `son-satışlar.task` | `recent-sales.task` |
| | `rekor-satışlar.task` | `record-sales.task` |
| | `şube-toplamları.task` | `branch-totals.task` |
| | `aylık-satışlar.task` | `monthly-sales.task` |
| `eposta` | `hatırlatma.task` | `reminder.task` |
| | `kalem-listesi.task` | `item-list.task` |
| | `haftalik-tahsilat.task` | `weekly-collection.task` |
| | `açık-toplam.task` | `open-total.task` |
| | `ekip-raporu.task` | `team-report.task` |
| | `gerçek-gönderim.task` | `real-sending.task` |
| `kütüphane` | `çok-geciken.task` | `very-late.task` |
| | `özet-liste.task` | `summary-list.task` |
| | `satış-payları.task` | `sales-shares.task` |
| `ofis` | `şube-raporu.task` | `branch-report.task` |
| | `sipariş-önerisi.task` | `order-proposal.task` |
| | `haftalik-takip.task` | `weekly-follow-up.task` |
| `şirket` | `1-satışlar.task` | `1-sales.task` |
| | `2-ödemeler.task` | `2-payments.task` |
| | `3-gecikenler.task` | `3-overdue.task` |
| | `4-ürünler.task` | `4-products.task` |
| | `5-hedefler.task` | `5-targets.task` |
| | `6-ay-raporu.task` | `6-month-report.task` |
| `gizlilik` | `maskeli-liste.task` | `masked-list.task` |
| | `telefon-gizle.task` | `hide-phone.task` |
| `bölge` | `odenmemis-siparisler.task` | `us-orders.task` (Turkish format, `Import tr`) |
