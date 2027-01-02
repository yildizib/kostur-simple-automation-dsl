# Definition of the Koştur language

Version 0.1 (draft). Explains the language for people. The binding rules are in [spec.md](spec.md); if the two disagree, `spec.md` holds.
Details of the verbs: [verbs.md](verbs.md) · Errors: [errors.md](errors.md) · Examples: [examples.md](examples.md)

## 1. What is the language for?

Koştur is an automation language that AI writes and that someone who does not program reads and approves.
It works with tables: it opens them, filters rows, calculates, combines and saves. Work such as Excel, CSV, e-mail and masking
comes from libraries: [libraries.md](libraries.md).

Three basic ideas:

1. **Every step begins with a verb** and works on the current table.
2. **Data does not change in place.** Every step produces a new table, the source file is not touched.
3. **Everything with an effect outside is visible.** Permissions are written on the `Use` line, approvals on the `Ask me` line, and sending without approval on a line of its own.

There are no variables, loops or functions.

## 2. The task file

The extension is `.task`, the encoding UTF-8. One file is one task.

```task
Late invoice reminders

When     every weekday at 09:00
Use      faturalar.xlsx, customers.xlsx, Send email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Keep   Son Ödeme before today
  Match  with customers.xlsx by Müşteri Kodu
  Send email  once per Fatura No
    to        E-posta
    subject   "Ödeme hatırlatması"
    body      "Sayın {Müşteri}, {Tutar} TL ödemeniz gecikti."
    if empty  skip and tell me

Ask me   before Send email
```

| Section | The question of the person | Required? |
|---|---|---|
| first line | What is this task called? | yes |
| `Import` | Which ready parts does it use? | if there is a region or another part; files and e-mail need none |
| `When` | When will it run? | no; `kostur schedule` sets up the schedule (section 9) |
| `Use` | What may it touch? | if a file or e-mail is used |
| `Do` | What will it do? | yes |
| `Ask me` | Where will it ask me? | if there is a `Send email`, unless the next line is there |
| `Send without asking` | What may go out without a question, and how much? | no; it takes the place of `Ask me before Send email` |

- The sections are written in the order above, each at most once.
- `Use` contains all files that are read and written and, if needed, `Send email`. `Draft email` sends nothing and is not written there.
- A file in `Use` can say what it is for: `faturalar.xlsx as input` is only read, `collection.xlsx as output` is only written. The role is optional; with it
  the reader sees the results of the task at once, and `check` refuses a step that does something else with the file.
- A result `as output` is written without a question, also when the file is there from the last run. The old file is not lost: it moves to the folder `old` and
  gets the day it was written, such as `old/collection 2027.01.04.xlsx`. With `collection.xlsx as output replacing old` no copy is kept.
  `Ask me before Save` still asks. A file without a role is written over only after a question, and then no copy is kept.
- `Use  every .xlsx in şubeler` lets the task read every Excel file of a folder; it never lets it write one.
- A long `Use` line goes on in the next line after a comma. The next line starts with spaces:

```
Use      faturalar.xlsx as input, customers.xlsx as input,
         collection.xlsx as output, Send email
```
- `Ask me before` is followed by `Send email`, `Save` or both, separated by a comma.
- A task that sends has either `Ask me before Send email` or `Send without asking`, never both ([below](#sending-without-a-question)).
- What happens when a value is empty while sending is not a section: it is the line `if empty` below `Send email` or `Draft email`. `if empty  skip and tell me` leaves the row out
  and names it; `if empty  stop`, or no such line, stops the task before anything is written or sent ([verbs.md](verbs.md#send)).
- `When` is written in four forms: `every day at 09:00`, `every weekday at 09:00` (Monday to Friday), `every Monday at 09:00`,
  `every month on day 1 at 09:00`. The day of the month can be at most 28, because not every month has 29-31.

A long job is easier to read as several short tasks, each of which reads the files that an earlier one has written. The six tasks in
[samples/en/company/](../../samples/en/company/README.md) close the month of a company in this way.

## 3. Writing rules

- One step per line. The details of a step that comes from a library are written below it as `field  value`. Section names are written at the start of the line, steps are indented.
- Verbs and section names begin with a capital letter (`Keep`), the other words of the language are lowercase (`before`).
- Extra spaces between words do not matter; you may align as you like.
- A line that begins with `#` is a comment. A comment cannot be written at the end of a step.
- Files are in the folder of the task file or in its subfolders.

### Names

- A column name is written exactly like the header in the file: `Son Ödeme`, `E-posta`. It can contain spaces.
- If the name contains a word or symbol of the language, such as a comma, a colon, `by`, `to`, `is`, `and`, `or`, `in`, `at`, `as`, `per`,
  `from` or `until`, square brackets are used: `[Paid by]`, `[Check in]`. Every column can be written with brackets, and the error message shows how.
  In a condition and in a calculation, names such as `Tutar (TL)` need brackets too: `[Tutar (TL)]`.
- A file name has an extension (`rapor.xlsx`); a name given with `Call it` has none.

### Texts

- They are written in double quotes. `""` puts a quote inside, `\n` a new line.
- `{Column}` is replaced by the value in that row. For the braces themselves, write `{{` and `}}`.
- In a text, numbers appear as `12.500,50`, dates as `31.12.2026` and yes/no as `evet` / `hayır`.

### Library words

`Library`, `Step`, `File` and `Native` are used only in `.lib` files.

## 4. Values

Types are not written, they are understood from the data.

| Type | Written in a task | Read from Excel and CSV |
|---|---|---|
| Number | `1000`, `0.20`, `1250.50` | number cell, `1.250,50`, `1.250` (one thousand two hundred and fifty), `1.25` |
| Date | `31.12.2026`, `2026-12-31`, `today`, `30 days ago`, `last day of last month`, `last day of this month` | date cell and the first two forms |
| Yes/no | `yes`, `no`, `evet`, `hayır` | the same words |
| Text | `Aydın` or `"Aydın"` | everything else |
| Empty | only `is empty` / `is not empty` | empty cell |

- In a task file the decimal sign is always a point, and there is no thousands separator.
- How values are written in a data file changes by region. The table shows the format of Turkey; for data in the US format write `Import en-us`.
- Strings of digits that begin with zero are text: `001`, `05321234567`. This keeps codes and telephone numbers intact.
- A quoted value is always text: `"2026"`. In a text column, an unquoted value counts as text too.
- If a value contains a comma, a parenthesis, `and`, `or` or a word such as `over`, it needs quotes.

## 5. Conditions

Used in `Keep`, `Remove` and `Choose`.

| Written | Type | Meaning |
|---|---|---|
| `is`, `is not` | all | equal, not equal |
| `is any of a, b`, `is none of a, b` | all | equal to one of them, equal to none of them |
| `over`, `under` | number | greater, less (without the limit itself) |
| `at least`, `at most` | number | the limit itself or greater, the limit itself or less |
| `before`, `after` | date | earlier, later (without that day) |
| `from`, `until` | date | that day or later, that day or earlier |
| `in <period>` | date | the day is in the period |
| `contains` | all | the text seen on the screen contains this |
| `is empty`, `is not empty` | all | the cell is empty, is filled |

- **And, or:** both sides are a complete condition: `Ödendi is no and gecikme over 60`, `Stok under 100 or Stok is empty`.
- **Both on one line** need parentheses, because people read such a line in two ways:
  `Ödendi is no and (Tutar at least 3000 or gecikme over 60)`. Without them `check` shows both ways to write the line.
- **Several values of one column:** `şehir is any of Aydın, İzmir`. For "neither of them" write `şehir is none of Aydın, İzmir`;
  `şehir is not Aydın or şehir is not İzmir` is true for every city, so `check` refuses it.
- **Periods**, always whole days: `in last week` (Monday to Sunday), `in last month`, `in last year`, `in this month`,
  `in last <n> days`, `in next <n> days`. `last month` is the calendar month before this one. `in last 7 days` and `in next 7 days` are seven days
  and both include today. A scheduled task needs no change: the period moves with the day of the run. `explain` and `try` show the real
  first and last day: `Tarih is in last month (today that is 01.11.2026 to 30.11.2026)`.
- **The end of a month** is a day like `today`: `Vade before last day of last month`, `last day of this month - Vade`. Its real day is shown in the same way.
- In a list, put a space after the comma: `is any of 1250, 50`. `1250,50` is refused, because it may also be one number.
- `is` and `contains` ignore case; `I`, `İ`, `ı`, `i` count as the same.
- **Two columns of the same row:** after `over`, `under`, `at least`, `at most`, `before`, `after`, `from` and `until`
  write the name of the other column:
  `Ödenen under Tutar`, `Ödeme Tarihi after Vade Tarihi`. After `is` and `is not` write it in brackets: `Teslim Şehri is [Fatura Şehri]`;
  without brackets it is a value. Both columns must have the same type. To compare with a calculation, first make a column with `Add`.
- If a word is a value and also the name of a column, `check` does not guess: write `[Van]` for the column, `"Van"` for the value.

**Empty cells:** An empty cell satisfies the conditions `is empty`, `is not <literal>` and `is none of <literals>`, and no others.
When two columns are compared and one of the two cells is empty, only `is not` is satisfied. To keep the unpaid ones too, say so:
`Ödenen under Tutar or Ödenen is empty`.
If the task does not say what happens to an empty cell, the result has a notice with the rows and the line to write.

## 6. Calculations

Written in `Add`.

- The operations are `+ - * /` and parentheses. Multiplication and division come first. There is a space on both sides of an operation;
  that is why `E-posta` is not a subtraction.
- Numbers are calculated with each other. `date - date` gives the number of days, and a date
  plus or minus `<n> days` gives a date: `Vade - 3 days`.
- `, rounded to 2` at the end rounds the result, with a half going up as in Excel: `Add oran: Ödenen / Tutar * 100, rounded to 2`. Nothing is rounded by itself; only the screen
  and the texts show two decimals.
- `month of Vade` gives `2027-03`, `year of Vade` gives `2027`.
- If one of the values is empty, the result is empty; it does not count as zero. If an empty cell means zero, write `Fill Ödenen with 0` first.
- `Total` and `Average` leave empty cells out, and the result has a notice with their rows. `Count` counts rows, with empty cells or without.
- In a text with `{Column}`, if that column is empty, the whole text is empty.
- Division by zero stops the task.

## 7. How a task runs

1. **Checking comes first.** All writing, column, type and permission errors are listed before the work begins.
2. **First compute, then take effect.** `Save` and sending are applied in order after all steps have been computed
   successfully. If there is an error while computing, no file is written.
3. **Permission:** a file or e-mail that is not on the `Use` line cannot be reached. A library cannot give itself permission, and it names no file: every file stands in the task.
4. **Approval:** `Send email` asks before it sends, unless the task has the line `Send without asking` ([below](#sending-without-a-question)). `Draft email` asks nothing, because it sends nothing. `Save` asks if it would write over an existing file that is not `as output`; the old file of an `as output` moves to the folder `old`.
   If the question cannot be asked, the answer counts as "no".
5. **The source is protected:** `Save` cannot write to a file that the task opens or matches with.
6. **Everything skipped is told:** an empty address, a record without a match, an e-mail that was sent before.

`Send email` really sends ([libraries.md](libraries.md#e-mail-draft-email-and-send-email)); it is written the same way in `Use` and after `Ask me before`; on the line `Send without asking` only the channel is written, `email`.
After `Send email` the line says how often the same person may get it: `once per Fatura No`, `once per E-posta every 7 days`, or `every time`. Without it the task is refused.

- **The days count from the day in `When`.** With `When every Monday at 09:00` and `every 7 days`, a computer that was off on Monday, or an approval on Thursday, does not make the next Monday skip.
  Without a `When` the day of the preparation counts.
- **If you rename the task, or change `once per` or `to`, everyone can get it again.** `check`, `try` and the approval then warn you and name the old one.
- **If sending is interrupted**, for example because the connection dropped, one e-mail may have arrived without anybody knowing. It is never sent again by itself: the next run asks about it.
- **Who already got one e-mail still gets the next one.** With two `Send email` steps, a person whom the first step leaves out because it was sent before goes on to the second. A `Save` after a `Send email`
  therefore also writes those who were sent to on an earlier day.

`Draft email` has the same fields and sends nothing: it shows the e-mails on the screen, or writes them to a file with `Draft email  as taslaklar.xlsx`. To go from drafts to real
sending, change the word, say how often, and add `Send email` to `Use` and to `Ask me`.

## 8. Reading a table

- Excel (`.xlsx`) and CSV (`.csv`) files are known by their extension and need no `Import`. In Excel the first sheet is read; in CSV the separator (`;`, tab or `,`) is understood from the file.
- The header row is the fullest row within the first 10 rows whose cells are all text. Titles above it,
  such as "2026 Invoice List", are skipped.
- Several files with the same columns are read as one table: `Open izmir.xlsx, ankara.xlsx, file name as Şube`. The rows stand one below the other, and the
  new column `Şube` says which file a row comes from. `Open every .xlsx in şubeler` reads all Excel files of a folder, also those that come later.
- Rows that are completely empty are skipped. Two columns with the same name are an error.

## 9. Approving

Before something is sent, or a file is written that needs your approval, `run` and `approve` show one screen for it:

```
Send email: 2 records will be sent.

Look at this first:
- 'E-posta' and 'Müşteri' are empty, skipped (faturalar.xlsx row 9)
- 2 of 2 addresses never got anything from this task before: demir@example.com, ayse@example.com

Who is included:
- Only these rows remain: Ödendi is hayır.

One of the 2, the most unusual: its 'Tutar' is 12.500,50, the usual is 8.650,25:
    to: demir@example.com
    subject: Ödeme hatırlatması
    body: Sayın Demir Ltd, 12.500,50 TL borcunuz var.

Send email: 2 records will be sent. Do you approve? [y/n/list]
```

- **Look at this first** holds what may be wrong: rows that were left out, addresses that never got anything from this task, a history that starts from zero, a number more than 10 times
  the usual one (the median). The part is missing when there is nothing to say.
- **Who is included** repeats the conditions of the task, so you can compare them with the text of the message.
- The example is the record that stands out most, because a mistake is seen there first.
- `y` approves. `list` shows all records and asks again. Anything else, also an empty Enter, does not approve. Every e-mail step and every file has its own question.

### Scheduling and approving later

A task can be prepared while you are not at the computer, and you approve it later:

| Command | What does it do? |
|---|---|
| `kostur prepare gorev.task` | computes, writes the files that need no question, and stores everything else for your approval |
| `kostur pending` | shows what is waiting in the folder, or a preparation that failed |
| `kostur approve gorev.task` | shows what is stored, asks, and applies it if you say yes |
| `kostur schedule gorev.task` | has the preparation done by itself at the time on the `When` line (macOS and Linux) |
| `kostur schedule --list`, `kostur schedule --remove gorev.task` | lists the schedules, removes one |

- **A scheduled task sends nothing by itself**, unless it has the line `Send without asking`. It only prepares and shows a notification. The notification contains no customer data.
- What you approve is what was prepared; even if the Excel file changes later, the stored content is sent. That is why `approve` shows the date of the preparation.
- If the task or a `lib/` file it uses changed afterwards, `approve` does not apply it and asks you to prepare again.
- **A new preparation loses nothing that still waits.** With `once per` the new record takes the place of the old one for the same customer; whoever is not in the new preparation keeps waiting. With `every time`
  both preparations wait, because nobody can tell which records are the same. Of a file only the newest version waits.
- `approve` asks about the last preparation first, then about each older one separately, with its date and the warning that the situation may have changed: an invoice may have been paid since.
- Records from before a change of the task can no longer be approved. `approve` says how many there are and asks whether to delete them; without a `y` they stay.
- If a preparation fails, what waited before still waits.
- If you say "no", you are asked separately whether to delete it. If you do not delete it, it keeps waiting.
- If the computer is asleep at that time, the preparation is done when it wakes up. **If the computer is off or you are not logged in**, that run is
  missed on macOS; on Linux it is done once at the next login.
- If the task is in Desktop, Documents, Downloads or iCloud Drive, macOS may not allow access in the background; `schedule` tells you so.
- Linux needs `systemd`; most desktop distributions have it. For notifications `notify-send` must be installed.

### Sending without a question

A small report that goes to your own team every day does not need your approval every day. For this a task may end with a line of its own, in the place of `Ask me before Send email`:

```
Send without asking   email, at most 20
```

It is for messages whose text and addresses hardly change, not for letters to customers. Four rules keep it safe:

- **The limit is required.** If a run has more e-mails than that, nothing goes out without a question, and all of them wait for your approval.
- **The first time you are asked**, and again after every change of the task or of a `lib/` file it uses.
- **A new address waits.** Only addresses that you said yes to get the e-mail without a question, so a typing error in the data does not send your figures to a stranger.
- **You are told.** The notification says how many were sent and how many wait; `kostur pending` names the addresses, and says why something waits or why the sending stopped.

The line also holds when you start the task yourself with `kostur run`. With it, write `once per <column> every 1 days` and not `every time`: otherwise a second run on the same day sends everything again, and `check`
warns about that.

## 10. Grammar

The full grammar, AST, type rules and error codes: [spec.md](spec.md).
