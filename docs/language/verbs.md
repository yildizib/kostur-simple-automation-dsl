# Verb reference

The core has 17 verbs. Each one takes the current table and leaves a new table.
General rules: [overview.md](overview.md) · Exact behaviour: [spec.md](spec.md), section 11

| Verb | What it does | Similar in Excel |
|---|---|---|
| [Open](#open) | opens a file, several files as one table, or a named result | open a file; copy the sheets of the branches below each other |
| [Call](#call) | gives the result a name | a separate sheet |
| [Match](#match) | brings columns from another table | VLOOKUP |
| [Keep](#keep-and-remove) | keeps the rows that satisfy the condition | filter |
| [Keep highest, first ...](#keep-highest-latest-first) | keeps the highest, newest or first rows, also of each group | top 10 filter, removing duplicates |
| [Remove](#keep-and-remove) | removes the rows that satisfy the condition | reverse filter |
| [Fill](#fill) | writes a value into the empty cells of a column | find empty cells and type |
| [Add](#add) | adds a new column to every row | dragging a formula down |
| [Choose](#choose) | writes a value depending on the case | nested IF |
| [Sort](#sort) | sorts | sort |
| [Total](#total) | groups and adds up | pivot table |
| [Average](#average) | groups and takes the average | pivot table |
| [Count](#count) | groups and counts the rows | pivot table |
| [Summarize](#summarize) | several totals, averages and dates of each group at once | pivot table with several values |
| [Join](#join) | joins the values of a group into one text | TEXTJOIN |
| [Show](#show) | shows the table on the screen | - |
| [Save](#save) | saves to a new file | save as |
| [Only](#only) | leaves only the listed columns | deleting columns |
| [Draft](#draft) | shows the e-mail of every row, or writes them to a file; sends nothing | the preview of a mail merge |
| [Send](#send) | sends an e-mail for every row, after you approve | mail merge |

## Open

```
Open <file>
Open <file>, <file>
Open <file>, <file>, file name as <new-column>
Open every .<extension> in <folder>
Open every .<extension> in <folder>, file name as <new-column>
Open <given-name>
```

- Replaces the current table. The first step in `Do` must be `Open`.
- The file type is known by the extension: `.xlsx` or `.csv`; no `Import` is needed. The file must be written on the `Use` line.
- Names given with `Call it` are not written in `Use`.
- Several files become one table: their rows stand one below the other, in the order written. Excel and CSV can be mixed.
- The files must have the same column names; the order may differ. If not, the task stops and says which column is missing or extra in which file.
- `file name as` adds a column that says which file a row comes from: `izmir` for `izmir.xlsx`.

```
Open   izmir.xlsx, ankara.csv, file name as Şube
Total  Tutar by Şube as Toplam Tutar
```

- `Open every .xlsx in şubeler` opens all Excel files in the folder `şubeler`, in the order of their names. A file that is put there tomorrow is read without a
  change in the task. `Use` names the folder the same way: `Use  every .xlsx in şubeler`.
- The folders inside it, such as `old`, and the files Excel makes while a file is open (`~$...`) are not read. `try` and `run` list the files that were opened.
- An empty folder stops the task. The result is saved somewhere else: `Save` into the same folder is refused, because the next run would read it.

## Call

```
Call it <given-name>
```

- Gives the current table a name; the table does not change. Later `Open <given-name>` goes on from there.
- The same name cannot be given twice.

## Match

```
Match with <file | given-name> by <column>
```

- `<column>` must exist in both tables under the same name. The remaining columns of the other table are added.
- The number of rows does not change. For a row without a counterpart the new columns stay empty, and this is reported.
- If a key appears twice in the other table, it is an error, because it is not clear which one to take.
- If another column exists in both tables, the one of the first table is kept, and this is reported.
- Keys are compared exactly; upper and lower case matter. An empty key matches nothing.

## Keep and Remove

```
Keep <condition>
Remove <condition>
```

```
Keep   Son Ödeme before today
Keep   Ödendi is no and (Tutar at least 3000 or gecikme over 60)
Keep   durum is any of acil, uyarı
Keep   Şehir is none of Aydın, İzmir
Keep   Ürün contains koltuk
Keep   Fatura Tarihi in last month
Keep   Ödenen under Tutar
Keep   Teslim Şehri is [Fatura Şehri]
Keep   Teslim Şehri is not [Fatura Şehri]
Remove Tutar under 100
```

- For "100 and above" write `Keep Tutar at least 100`, because `over 100` does not include 100. This line also leaves out rows with an
  empty amount; `Remove Tutar under 100` keeps them. "100 and below" is `at most 100`.
- For a month, a week or a year write a period, not two dates that change every time: `in last month`, `in last week`, `in last year`, `in this month`,
  `in last 30 days`, `in next 7 days`. `from` and `until` include the day, `after` and `before` do not.
- The end of a month is a day too: `Keep Vade before last day of last month`. The other one is `last day of this month`; there is no `first day` and no `next month`.
- To compare with another column of the same row, write its name; after `is` and `is not` write it in brackets.
  If one of the two cells is empty the row does not satisfy the condition (except `is not`).
- If an empty cell decided whether a row stays, a notice names the rows and shows the line with the other answer:
  `3 rows were left out because 'Ödendi' is empty: faturalar.xlsx rows 4, 7, 9. To keep such rows, write: Keep Ödendi is no or Ödendi is empty`.
  To leave them out on purpose and without a notice: `Keep Ödendi is no and Ödendi is not empty`.
- `and` and `or` may stand on one line; when both are used, parentheses are required. Two `Keep` lines one below the other mean the same as `and`.
- All conditions: [overview.md](overview.md), section 5.

### Keep highest, latest, first

```
Keep [<n>] highest <number-column> [per <column>, ...]
Keep [<n>] lowest <number-column> [per <column>, ...]
Keep [<n>] latest <date-column> [per <column>, ...]
Keep [<n>] earliest <date-column> [per <column>, ...]
Keep first per <column>, ...
```

```
Keep highest Tutar per Müşteri
Keep latest Ödeme Tarihi per Müşteri
Keep 3 highest Tutar per Şehir
Keep 10 highest Tutar
Keep lowest Birim Fiyat
Keep earliest Fatura Tarihi per Müşteri
Keep first per E-posta
```

- `highest` and `lowest` are for numbers, `latest` and `earliest` for dates. Whole rows stay, with all their columns, in the order of the table; no `Sort` is needed.
- `Keep first per E-posta` leaves one row for each address: the one on top of the table at that moment. This removes repeated rows; to choose which one
  stays, sort first.
- If two rows have the same value, the one higher in the table is taken and a notice names both.
- A row without a value, or without the column after `per`, is left out and a notice names it.

## Fill

```
Fill <column> with <value>
```

```
Fill Ödenen with 0
Fill Şehir with "bilinmiyor"
```

- Only the empty cells change, in the table of the task; the file stays as it is. The value has the type of the column: a number, a date, `yes`/`no` or a text.
- It is one fixed value, not another column. Text with a comma or a word such as `and` goes in quotes, and so does a code made of digits: `Fill Kod with "000"`.
- Use it if an empty cell really means that value. Then the calculation below it counts every row, and there is no notice about empty cells.

## Add

```
Add <new-column>: <expression>
Add <new-column>: <expression>, rounded to <n>
Add <new-column>: "<template>"
```

```
Add gecikme: today - Son Ödeme
Add net: (Tutar - İndirim) * 1.20
Add fatura tutarı: Tutar + Kargo
Add birim fiyat: Tutar / Adet
Add ulaşılan: Satış / Hedef * 100, rounded to 2
Add hatırlatma: Vade - 3 days
Add ay sonunda gecikme: last day of last month - Vade
Add ay: month of Vade
Add mesaj: "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- The name of an existing column cannot be used; values do not change, a new column is added.
- A date plus or minus `<n> days` is a date. The word `days` is required, and `n` is a fixed whole number. There are no weeks or months: two weeks are `14 days`.
- In a report about a month write `last day of last month`, not `today`: the delays are then the same on whatever day of the next month it runs.
- `, rounded to 2` at the end rounds the result to 2 decimal places; 0 to 6 can be written, and 0 gives a whole number. A half goes up, as in Excel: `2.345` becomes `2.35`.
  Only the finished result is rounded, and the later steps and the files get the rounded number. So round after a limit is checked: 119.996 would become 120 and meet `at least 120`. Without it nothing is rounded: a file gets all the decimals of a division.
- `month of <date column>` gives `2027-03` and `year of <date column>` gives `2027`. Both are text, so sorting follows the calendar and two years do not mix:
  `Total Tutar by ay as Tutar`.

## Choose

```
Choose <new-column>
  "<template>" when <condition>
  "<template>" otherwise
```

```
Choose oran
  0.05 when Tutar over 10000
  0.03 when Tutar over 5000
  0    otherwise
Add prim: Tutar * oran
```

- The options are tried from top to bottom, the first match wins. The narrowest condition is written at the top: first `at least 500`, then `at least 100`.
- `otherwise` is required and comes last.
- A number without quotes is a number and can be calculated with. All lines give a number or all lines give a text in quotes; a mixture is an error.

## Sort

```
Sort by <column>
Sort by <column>, highest first
```

- The default is from small to large; for dates, `highest first` puts the newest at the top.
- Empty cells go to the end in both directions.

## Total

```
Total <number-column> by <column>, <column> as <new-column>
Total <number-column> as <new-column>
```

- One row remains for every group. The result has **only the `by` columns and the total**.
  Every column needed in a later step (for example `E-posta` if you will send e-mail) is written in the `by` list.
- You give the total its name after `as`. It may be the name of the column that is added up: `Total Tutar by Müşteri as Tutar`. It cannot be one of the `by` columns.
- Without `by` the whole table is added up into one row: `Total Tutar as Genel Toplam`.
- Empty cells are not part of the total; the run names their rows. If all cells of a group are empty, its total is 0.
- Rows with an empty key form a group of their own.

## Average

```
Average <number-column> by <column>, <column> as <new-column>
Average <number-column> as <new-column>
```

- Written like `Total`: `Average Tutar by Müşteri as Ortalama Tutar`.
- Empty cells are left out and do not count as 0; the run names their rows. If an empty cell means 0, write `Fill Tutar with 0` first.
- If all cells of a group are empty, its average is empty.

## Count

```
Count by <column>, <column> as <new-column>
Count as <new-column>
```

- One row remains for every group, with the number of its rows. Rows with empty cells are counted too.
- Without `by` the result is one row with the number of all rows: `Count as Fatura Sayısı`.

## Summarize

```
Summarize by <column>, <column>
  total <number-column> as <new-column>
  average <number-column> as <new-column>
  highest <number-column> as <new-column>
  lowest <number-column> as <new-column>
  latest <date-column> as <new-column>
  earliest <date-column> as <new-column>
  count as <new-column>
```

```
Summarize by Müşteri
  count                as Fatura Sayısı
  total Tutar          as Toplam
  latest Ödeme Tarihi  as Son Ödeme
```

- One row remains for every group, with the `by` columns and one column for each line, in the order of the lines. Write only the lines you need.
- Without `by` the whole table gives one row: `Summarize`, and the lines below it.
- Each line gives what the verb alone would give. For one result `Total`, `Average` or `Count` is enough.
- `highest` gives only the value. If you need the whole row, such as the number of the largest invoice, use `Keep highest Tutar per Müşteri`.
- Empty cells are left out, and the run names their rows for each line. `count` counts rows, with empty cells or without.

## Join

```
Join <column> by <column>, <column>
```

- One row remains for every group. The result has **only the `by` columns and the joined column**, which becomes text.
- The values are written one below the other, in the order of the rows, separated by a line break. Empty cells are skipped; if all are empty, the result is empty.
- Numbers, dates and yes/no are written in the format in effect. Equal values are not merged.
- Use it to put every item of a customer into one e-mail: `Join Kalem by Müşteri, E-posta`, then `Draft email` or `Send email  once per E-posta`.

## Show

```
Show
```

- Writes the current table to the screen. The table does not change, and no approval is needed.

## Save

```
Save as <file>
```

- The file is an `.xlsx` or a `.csv` file, and it must be written on the `Use` line.
- It cannot write to a file that the task reads.
- If the file is there already, the `Use` line decides: `as output` moves the old one to the folder `old` with the day it was written, `as output replacing old`
  replaces it without a copy, and without a role `Save` asks before it writes over the file.
- The saved file cannot be opened again in the same task; use `Call it` for that.

## Only

```
Only <column>, <column>, ...
```

- Only the listed columns remain, in the order they are written. The others are dropped.
- Use it before `Save` to take personal data out of a file that will be shared.

## Draft

```
Draft email
Draft email  as <file>
  to       <text>
  subject  <text>
  body     <text>
```

- Prepares the e-mail of every row and sends nothing. Nothing is asked, and `Use` and `Ask me` do not name it.
- Without a file the e-mails are shown on the screen. With `as taslaklar.xlsx` they are written to that file, with one column for each field and the column `last sent`; the rules are those of [Save](#save),
  so the file is in `Use`, best `as output`.
- If this task really sent to an address before, the draft says on which day: below the e-mail on the screen, in the column `last sent` in the file.
- A scheduled task has nobody at the screen; with `When` the file is required.
- A draft counts as sent to nobody, so it has neither `once per` nor `every time`. A row with a wrong address is left out and reported, and the line `if empty` holds as in [Send](#send).

```
Draft email  as taslaklar.xlsx
  to       E-posta
  subject  "Ödeme hatırlatması"
  body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

## Send

```
Send email  once per <column>
Send email  once per <column> every <n> days
Send email  every time
```

```
Send email  once per E-posta every 7 days
  to       E-posta
  subject  "Ödeme hatırlatması"
  body     "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
```

- Really sends one e-mail for every row, after you approve it on [one screen](overview.md#9-approving) with the warnings, the conditions and an example. `Use` has `Send email`, and the task ends with `Ask me   before Send email`.
- With `Send without asking   email, at most 20` in its place, addresses you approved before get it without a question ([overview](overview.md#sending-without-a-question)).
- The line always says how often the same person may get it; without it the task is refused. `once per E-posta` sends only once to the same value; with `every 7 days` again after 7 days;
  `every time` sends at every run.
- The next step gets every row with a usable address and no missing value, also those who got this e-mail before and are not sent it again. So a second `Send email` reaches them too, and a `Save` after it
  writes them as well: the file is not a list of today's e-mails.
- The line `if empty` says what happens to a row with an empty value in `to`, `subject`, `body` or `once per`:

```
  if empty  skip and tell me
  if empty  stop
```

  With `if empty  skip and tell me` the row is left out, and a notice names the row and the column. With `if empty  stop` the task stops before anything is written or sent; without the line
  it is the same. The line is written next to the fields, also under `Draft email`; under any other step it is refused.
- `a@x.com` and `A@X.com` are the same person.
- Nothing is imported. The server and the sender are in the file `email.toml`: [libraries.md](libraries.md#e-mail-draft-email-and-send-email).

## Mask and others

These are not core verbs but steps that come from a library: [libraries.md](libraries.md).
