---
name: writing-kostur-tasks
description: Use when writing, editing, explaining or fixing a Koştur automation task (.task file), or a Koştur library (.lib file), when a user describes a recurring Excel, CSV, e-mail or data masking job to automate with Koştur, or when `kostur check` reports an error (`sütunu yok`, `izin yok`, `diye bir adım yok`, `tanınmıyor`).
---

# Writing Koştur tasks

In Koştur, AI writes the task and someone who does not program reads and approves it. A task that runs correctly but that the person
cannot understand when reading it has failed. A step that is not on this page or in an imported library does not exist in the language; do not invent one.

## Order of work

1. **Learn the columns:** `kostur columns dosya.xlsx`. If the command is missing, ask the person for the header row.
   Names and types are enough; do not ask for customer data. The count of `empty cells` in the output shows that you must decide what happens to those rows.
   For a foreign file try `kostur columns dosya.csv --format en-us`; if dates show as `text` and numbers as `mixed`, the format is wrong.
2. **Write the task.** Use the column names exactly as they are in the header, letter by letter.
3. **Check:** `kostur check gorev.task`, then `kostur try gorev.task`. Neither writes a file or sends an e-mail.
   The error message names the line and often the fix. `try` shows row counts; to look at the produced values add a temporary `Show`, then remove it.
4. **Present it to the person:** the task text, the row counts and notices of the `try` result, and your assumptions.
   If you wrote `When`, say this: the person sets up the schedule with `kostur schedule gorev.task` (macOS and Linux); at that time the task is only
   prepared and sends nothing, except what the line `Send without asking` lets go; the person approves the rest with `kostur approve gorev.task`; if the computer is off, that run is
   missed on macOS and done at the next login on Linux.
   What nobody approved keeps waiting beside the next preparation: with `once per` a new record takes the place of the old one with the same key, with `every time` both wait and
   both are asked about. So write `once per <column>` in a scheduled task unless everybody must really get every message. After a change of the task older records can only be deleted.

The person gives the commands `kostur run`, `approve` and `schedule`. Before each question they see one screen: what will happen, what may be wrong, the conditions of the task, one example;
`list` shows all records, only `y` approves. Tell them to read the part `Look at this first`. If `kostur` is not installed, say clearly that the task was not tried.

## Template

```task
Weekly collection follow-up

When     every Monday at 09:00
Use      faturalar.xlsx as input, customers.xlsx as input, tahsilat.xlsx as output, Send email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Add    gecikme: today - Son Ödeme
  Match  with customers.xlsx by Müşteri Kodu
  Choose durum
    "acil"        when gecikme over 60
    "uyarı"       when gecikme over 30
    "hatırlatma"  otherwise
  Call   it geciken faturalar

  Sort   by gecikme, highest first
  Save   as tahsilat.xlsx

  Open   geciken faturalar
  Keep   durum is any of acil, uyarı
  Total  Tutar by Müşteri, E-posta as Tutar
  Send email  once per E-posta every 7 days
    to        E-posta
    subject   "Ödeme hatırlatması"
    body      "Sayın {Müşteri}, 30 günden fazla gecikmiş {Tutar} TL ödemeniz var."
    if empty  skip and tell me

Ask me   before Send email
```

This template really sends. If the person did not clearly ask for real sending, write `Draft email  as taslaklar.xlsx` instead, without `once per` or `every time`, add `taslaklar.xlsx as output` to `Use`,
leave `Send email` out of `Use`, and leave out the `Ask me` line.

The order of sections is fixed: `Import`, `When`, `Use`, `Do`, `Ask me`, `Send without asking`. The last two are written **after** all steps, at the end of the file.
`Use` contains every file named in the task (including the one that `Save` will write) and, if needed, `Send email`. `Draft email` is never written in `Use` or `Ask me`; only its file is in `Use`.
Give every file its role, so that the reader sees what it is for: `faturalar.xlsx as input` is only read, `tahsilat.xlsx as output` is only written. A file with the wrong role is K316.
`as output` also means that the file is written without a question and that an older one moves to `old/tahsilat 2027.01.04.xlsx`. Write `as output replacing old` only if the user says that no copy is needed,
and `Ask me before Save` if they want to be asked. A result without a role is written over after a question, without a copy; a scheduled task then waits for approval every time.
When the `Use` line gets long, end it with a comma and go on in the next line, indented; no other section can do this.
`When` is optional. An e-mail sent from inside a library must also be written on the `Use` and `Ask me` lines. If there is a `Send email`, `Ask me before Send email` is required, or in its place a line that lets it go out without a question:

```
Send without asking   email, at most 20
```

**Write this line only if the person asked for sending without approval**, for a small message to known addresses, such as a daily report to the own team; never for letters to customers, and never to get rid of an error.
The limit is required; take the real number of addresses, not a large one. Write `once per <column> every 1 days` with it, not `every time` (U02). Never write both lines for the same step (K319).
Tell the person: the first run asks, every change of the task makes it ask again, a new address waits, above the limit everything waits, and `kostur pending` shows who got it.

The `When` patterns are only these: `every day at 09:00`, `every weekday at 09:00`, `every Monday at 09:00`, `every month on day 1 at 09:00` (day 1-28).

## Verbs

| Pattern | Note |
|---|---|
| `Open <file>` or `Open <given-name>` | the first step; replaces the current table |
| `Open <file>, <file>, file name as <new-column>` | several files as one table, rows one below the other; the column names must be the same. `, file name as <new-column>` is optional: the name of the file without its extension, to tell the branches apart |
| `Open every .<extension> in <folder>` | all files of that type in a folder below the task, by name; `, file name as <new-column>` can follow. In `Use` the same words: `every .xlsx in branches`. Use it when files keep coming. Never `Save` into that folder with the same type |
| `Call it <given-name>` | later return with `Open <given-name>` |
| `Match with <file \| given-name> by <column>` | the column must have the same name in both tables; a key cannot repeat in the other table. If the names differ, copy first: `Add No: [Tedarikçi No]`, then `by No`. A row without a counterpart stays, its incoming columns are empty |
| `Keep <condition>` / `Remove <condition>` | filters rows |
| `Keep [<n>] highest <column> [per <column>, ...]` | whole rows with the highest value, of the table or of each group; also `Keep lowest Tutar`, and for dates `Keep latest Vade`, `Keep earliest Vade`. No condition on the same line. Not `by`, not `top 3`: `Keep 3 highest Tutar per Şehir` |
| `Keep first per <column>, ...` | one row for each value: the one on top at that moment; `Sort` first if it matters which one |
| `Fill <column> with <value>` | only the empty cells; a fixed value of the type of the column. Write it only if the person says that empty means that value |
| `Add <new-column>: <expression \| "template">` | the name of an existing column cannot be used. Row amount: `Add tutar: Adet * Birim Fiyat` |
| `Choose <new-column>` + option lines | the first match wins; `otherwise` is last and required. Every line gives a text in quotes, or every line gives a number without quotes for calculating: `0.05 when Tutar over 10000`, `0 otherwise`; a rate of 5% is `0.05` |
| `Sort by <column>[, highest first]` | if not written, small to large, old to new; empty ones last |
| `Total <column> [by <column>, ...] as <new-column>` | only the `by` columns and the total remain; rows with an empty `by` value also form a group. `as` is required and comes last; the name may be that of the totalled column, `Total Tutar by Müşteri as Tutar`, but not one of the `by` columns. Without `by` one row for the whole table |
| `Average <column> [by <column>, ...] as <new-column>` | the same for the average. Empty cells are left out, they are not 0 (B11); if the person says they mean 0, `Fill` first |
| `Count [by <column>, ...] as <new-column>` | the number of rows, empty cells or not; `Count as Fatura Sayısı` counts the whole table |
| `Summarize [by <column>, ...]` + one line for each result | `total`, `average`, `highest`, `lowest` (numbers), `latest`, `earliest` (dates) with `<column> as <new-column>`, and `count as <new-column>`; lowercase and indented. Only the `by` columns and the new ones remain. `highest` gives the value, not the row: for the row use `Keep highest ... per` |
| `Join <column> by <column>, ...` | only the `by` columns and the joined text remain; all items of a customer in one e-mail (one per line) |
| `Show` | writes to the screen |
| `Save as <file>` | `.xlsx` / `.csv`; cannot write to a file that is read |
| `Only <column>, ...` | only these columns remain |

## Libraries

`.xlsx` and `.csv` files are known by their extension and are **never** imported; and neither are `Draft email` and `Send email`; writing `excel`, `csv`, `email` or `smtp` on the `Import` line is an error. The others are named on the first line of the sections, for example `Import masking, en-us`; a task that needs none of them has no `Import` line. A library step is written with `field  value` lines below it; all fields are required.

| Import | What it brings |
|---|---|
| nothing (no import) | `Draft email` shows the e-mail of every row on the screen, `Draft email as <file>` writes them to a file; fields: `to`, `subject`, `body`. It sends nothing and asks nothing. **The default for every request about e-mail.** With `When` the file is required (K318). No `once per` and no `every time` here. In a library step only without a file |
| nothing (no import) | `Send email once per <column>`, `Send email once per <column> every <n> days` or `Send email every time`; one of the three is required. With the same fields `to`, `subject`, `body`; it **really sends**, so write it only if the person clearly asked for real sending; otherwise write `Draft email` and say how to switch. `Use` has `Send email`, and the end has `Ask me   before Send email`. Do not ask for the password, do not write it to any file. The person puts `email.toml` in the task folder: `server`, `port`, `security` (`starttls`/`ssl`), `user`, `sender`; and adds the password with `security add-generic-password -s kostur-<server> -a <user> -w` |
| `masking` | `Mask` fields: `from`, `first`, `last`, `into`; all characters are `*` except the first `first` and the last `last`; also works on a number column |
| `regex` | `Rewrite` (`from`, `pattern`, `with`, `into`): replaces the matches, `with ""` deletes them, if there is no match the text stays as it is. `Extract` (`from`, `pattern`, `into`): the first match, empty if none |
| `tr`, `en-us` | the format of numbers, dates, yes/no in the data; `tr` if not written. Does not change the constants in the task; at most one is imported |

A pattern is always in quotes. Fields written by hand, such as a telephone number, vary in format (`0533 222 33 44`); delete the separators before masking:

```
  Rewrite
    from     Telefon
    pattern  "[^0-9]"
    with     ""
    into     sade telefon
  Mask
    from     sade telefon
    first    0
    last     4
    into     gizli telefon
```

**`if empty`:** a line of its own below `Send email` or `Draft email`, next to the fields, nowhere else. `if empty  skip and tell me` leaves out a row with an empty value in `to`, `subject`, `body` or `once per`
and names it. `if empty  stop` stops the task before anything is written or sent; without the line it is the same. Write `skip and tell me` if the person did not say otherwise, and `stop` if a missing e-mail must not go unseen,
such as one report to one address. The section `Problem` of older tasks is K104.

**`once per` or `every time`:** Every `Send email` says how often the same person may get it. `every time` sends at every run; write it only if the person wants that, such as a report to their own team,
and say so when you present the task. A unique column decides who the person is, not the name (`E-posta`, customer code); two people can have the same name. Without `every`, nothing is ever sent to the same value
**again**. It takes a single column; for cases like "once for the same dues" first make a key: `Add aidat: "{Daire} {Son Ödeme}"`.
Who is left out because it was sent before still goes on to the next step: a second `Send email` reaches them, and a `Save` after a `Send email` also holds the rows sent on earlier days. Never
present such a file as the list of today's e-mails.

**Changing a task that already sent:** keep its name, its `once per` column and its `to` as they are. If one of them changes, everyone can get the e-mail again, and `check` warns with U05; tell the person
and ask before you go on. `every 7 days` counts from the day in `When`, so a late approval needs no larger or smaller number.

**Several results for the same groups:** one `Summarize`, never several totals joined with `Match`:

```
  Open   odemeler.xlsx
  Summarize by Öğrenci No
    count               as ödeme sayısı
    total Tutar         as toplam
    average Tutar       as ortalama ödeme
    highest Tutar       as en büyük ödeme
    lowest Tutar        as en küçük ödeme
    earliest Ödeme Tarihi as ilk ödeme
    latest Ödeme Tarihi as son ödeme
```

**Dropping duplicate rows:** `Keep first per E-posta`, or with several columns `Keep first per Ad, Telefon`. A row with an empty cell in one of these columns is left out
(B08); ask the person about such rows. **The newest payment of each customer:** `Keep latest Ödeme Tarihi per Müşteri`.

There may be other libraries in `lib/` in the task folder; look before you write. If the same steps appear in several tasks, suggest a new
`.lib`:

```lib
Library tahsilat

Step     Overdue
  due    column
  days   number
  late   new column
Do
  Keep   due before today
  Add    late: today - due
  Keep   late over days
```

A library knows only its parameters and the columns it makes itself. Never write a column of the data in it (K611): add a parameter `paid  column`,
write `Keep paid is no` in the library and `paid  Ödendi` in the task. Its names have only the letters a-z and A-Z (K602); texts for the person stay
in the person's language, in quotes; write `yes` and `no`, not `evet` and `hayır`. `[name]` is the parameter too: `Keep left is [right]` compares two columns.

A library names no file (K612): `Open`, `Match with <file>` and `Save` belong in the task; a table that the library named with `Call it` can be opened in it. A
task opens its table before the first library step (K204). Only the columns that the task names leave the step; a column with a name of the library's own
is gone after it and never clashes with the data, so give every result a `new column` parameter.

Parameter types: `text`, `number`, `date`, `yes/no`, `column`, `new column`, `pattern`. `Native` instead of `Do` only connects to an installed Python
driver; do not invent the name of a driver that does not exist, tell the person if one is needed. A `Step` has
`Native send with <driver>` or `Native calculate with <driver>, gives <text | number | date | yes/no>`, and a file type or a channel (for `Send <channel>`) of your own is written so:

```
File     .<extension>
Native   read with <driver>, write with <driver>

Channel  <channel>
  to       text
Native   send with <driver>
```

If the numbers and dates of the files follow neither `tr` nor `en-us`, write a library with the format and import it instead of them:

```lib
Library de

Format
  decimal    ","
  thousands  "."
  date       "DD.MM.YYYY"
  yes        "ja"
  no         "nein"
```

## Conditions and values

- Operators: `is`, `is not`, `is any of`, `is none of`, `over`, `under`, `at least`, `at most`, `before`, `after`, `from`, `until`, `in <period>`, `contains`, `is empty`, `is not empty`.
- And, or: both sides are a complete condition, `Ödendi is no and gecikme over 60`. When a line has both, parentheses are required:
  `Ödendi is no and (Tutar at least 3000 or gecikme over 60)`. If such a line gets long, two `Keep` lines are easier to read; they mean `and`.
- Several values of one column: `şehir is any of Aydın, İzmir`, and for neither of them `şehir is none of Aydın, İzmir`.
  Never `is not ... or ... is not ...`: every row meets it (K314). Put a space after each comma of a list of numbers: `is any of 100, 250`.
- `over`, `under`, `before`, `after` do not include the limit; `at least` and `at most` do, and are only for numbers. "100 and above": `Keep Tutar at least 100`.
  In `Choose`, for "500 and above is large, 100 and above is medium": first `"büyük"  when Tutar at least 500`, then `"orta"  when Tutar at least 100`, last `"küçük"  otherwise`.
  `otherwise` also takes the empty value; if the column has empty cells, let the first option be `"bilinmiyor"  when Tutar is empty`.
- A part of a text: `Açıklama contains kargo`, without regard to upper and lower case.
- Two columns of the same row: `Ödenen under Tutar`, `Ödeme Tarihi after Vade Tarihi`; after `is` and `is not` the other column takes brackets,
  `Teslim Şehri is [Fatura Şehri]`, `Teslim Şehri is not [Fatura Şehri]`, because without them it is a value. Same type only (K303). No calculation in a condition: first `Add fark: Tutar - Ödenen`.
  If one of the two cells is empty the row is left out (except with `is not`): for "not fully paid" write `Ödenen under Tutar or Ödenen is empty`.
- A bare word that is a value and also the name of a column is refused (K315): `[Van]` is the column, `"Van"` the value.
- Date: `31.12.2026`, `today`, `30 days ago` (5 years: `before 1825 days ago`, say that it is approximate; 3 years is 1095 days).
  End of a month: `last day of last month`, `last day of this month`; no other form (no `first day of ...`, `end of ...`, `next month`; K203). In a report about a finished month use
  `last day of last month - Vade`, not `today - Vade`, so that a late run gives the same numbers.
  `from` and `until` include the day, `after` and `before` do not. December 2026: `Keep Tarih from 01.12.2026 and Tarih until 31.12.2026`; say that you assumed the year.
- Period, only after `in`: `last week` (Monday to Sunday), `last month`, `last year`, `this month`, `last <n> days`, `next <n> days` (n days, today included).
  There is no other form: no `this week`, `next month`, `last 2 months`. "Last month" is always `Keep Tarih in last month`, never two fixed dates and never
  `in last 30 days` (U04 in a monthly task). For "not in it" use `Remove`. In a task with `every weekday`, `is today` misses the weekend (U04).
- Yes/no: `yes`, `no`.
- Number: `1250.50`. A decimal point, no thousands separator.
- Calculation: `+ - * /` and parentheses, with a space on both sides. `date - date` gives the number of days; `Vade - 3 days` gives a date (the word `days`, a fixed whole number;
  two weeks are `14 days`, there are no months).
- Rounding: `Add oran: Ödenen / Tutar * 100, rounded to 2`, at the end of an `Add` line only, 0 to 6 places, half up. Write it for every percent, share, average or unit price that goes
  into a file; otherwise the file gets up to 28 digits. Do not round before a limit is checked or a `Total` is made: 119.996 would become 120 and meet `at least 120`. For a `Total` or `Average` add a step: `Add ortalama 2: ortalama, rounded to 2`.
- Per month or year: first `Add ay: month of Tarih` (`2027-03`) or `Add yıl: year of Tarih` (`2027`), then `Total Tutar by ay as Tutar`. Both are text. Only in `Add`, not in a condition or after `by`.
- Text: `"Sayın {Müşteri}"`; `""` for a quote, `\n` for a new line.
- A column whose name contains `by`, `to`, `is`, `and`, `or`, `in`, `at`, `as`, `per`, `from`, `until`, a comma or a colon: `[Paid by]`, `[Check in]`. Names with parentheses in a condition or calculation too: `[Tutar (TL)]`.
- A value with a comma, a parenthesis, `and`, `or` or an operator goes in quotes: `Ünvan is "Ak ve Oğlu (Van)"`.
- Files are in the same folder as the task or in a subfolder; an absolute path and `..` cannot be written.
- An empty cell satisfies only the conditions `is empty`, `is not <literal>` and `is none of <literals>`. A calculation or text made with an empty value is empty.
  The run names every row that an empty cell decided about (B08) or that could not be calculated (B09). Ask the person what should happen to such rows and write it:
  `Keep Ödendi is no or Ödendi is empty` keeps them, `Keep Ödendi is no and Ödendi is not empty` leaves them out; in `Choose` the first line is `"..." when Ödendi is empty`.
- A line that begins with `#` is a comment.

## Look before presenting to the person

The check command cannot catch these, because the task runs without an error:

| Question | Example |
|---|---|
| Is the sentence in the message still true with the filtered data? | if `Keep` removed delays newer than 30 days, "your total debt" is wrong |
| When it runs again, does it write to the same person again? | `once per <column>`, or `every time` only if that is wanted |
| Is a person in more than one row? | first combine with `Total`; for two people with the same name look at a unique column such as `E-posta`, not the name |
| Is the needed column still there after `Total`? | write the `E-posta` column in the `by` list |
| Does the file carry more personal data than needed (ID number, salary, telephone)? Did it stay in the shared file? | `Mask` does not delete the original column; drop it with `Only`. `Mask` does the hiding; `Rewrite` is only for deleting separators before it, because if the pattern does not match the data stays visible |
| What happens to an empty or unmatched row? | tell the person your assumption. In the notices of `try`, `B01` is a row skipped because it is empty, `B02` one with no counterpart in the other table |
| Can the request be read in two ways? | is "total debt" only the late ones or all unpaid ones? Say which one you chose |

## When the language has no equivalent

Loops, variables, `If`, "last quarter", attachments, moving files, reading PDF and web requests
do not exist. If such a request comes, tell the person the missing part and write the remaining
part. If nothing remains, do not produce another result under the name of the requested file; ask the person first. For "last quarter" two fixed dates can be used; say that they must be changed every quarter.

Instead of growing a long job in one file, split it into small tasks of at most 80 lines. Each writes a csv or Excel file `as output`, and a later one reads it `as input`.
Begin the file names with the number of the order (`1-sales.task`), say in the comment at the top which task reads the file, and put a calculation that several tasks need into a library.
`samples/en/company/` is a whole example with six tasks and five libraries, `samples/en/office/weekly-follow-up.task` one large task with a library for each calculation.
