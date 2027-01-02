# Error guide

Both people and AI read the error message. That is why every message line names the problem and, where possible, the fix:

```
Line 9: There is no column 'Müsteri'. Did you mean 'Müşteri'? The columns are: Müşteri, Tutar, E-posta
```

The messages of the program are English: the check phase, the run phase (questions, approval, waiting work, trace, `explain`) and the scheduling. The messages of the drivers in `libs/` are English too. Approval is answered with `y` or `yes`.
Every message ends with a code (`[K301]`). All codes: [spec.md](spec.md), section 15.
The most common ones follow.

## Found before the work starts (`check`)

| Message | Cause | Fix |
|---|---|---|
| `'Delete' is not a known step.` | a word that is neither in the core nor in an imported library | pick a verb from the list |
| `'Email' is not a known step. To see what would be sent, write: Draft email; to really send: Send email` | the old word for an e-mail | `Draft email` in `Do` only; `Send email` in `Use`, in `Do` and after `Ask me before` |
| `'Mask' is not a known step. Write 'Import masking'.` | the library is not imported | add it to the `Import` line |
| `The file type .xls is not known. The known ones: .csv, .xlsx` | no library for the file type | save the file as `.xlsx` or `.csv` in Excel |
| `.xlsx files are known without an import. Write: Import tr` | `excel` or `csv` is on the `Import` line | use the line in the message |
| `'Send email' is known without an import. Delete the Import line; ...` | `smtp` is on the `Import` line | do what the message says: no `Import smtp`, and `Send email` where `Email` stood |
| `'Draft email' is known without an import. Delete the Import line; ...` | `email` is on the `Import` line | do what the message says: `Draft email` in `Do`, and no `Email` in `Use` and `Ask me` |
| `'Draft email' sends nothing, so it needs no permission. Delete it from the Use line.` | `Draft email` is in `Use` or after `Ask me before` | delete it there |
| `'Send email' must say how often somebody may get it. Write one of these: ...` | nothing after `Send email` | add `once per <column>`, `once per <column> every <n> days` or `every time` |
| `A draft counts as sent to nobody, so it has no 'once per'. Write only: Draft email` | `once per` or `every time` after `Draft email` | delete it |
| `Nobody looks at the screen when a scheduled task runs. Write in the task: Draft email as <file>, ...` (K318) | a task with `When` shows its drafts only on the screen | name a file, and add it to `Use` |
| `A library writes no file. Write here only 'Draft email', or draft in the task, ...` (K612) | a step of a library names the file of its drafts | delete `as <file>` there, or write the step in the task |
| `Files opened together must have the same columns as the first one, izmir.xlsx. ankara.xlsx: missing 'Tutar'; extra 'Tutar TL'.` | a header is written differently in one of the files | give the columns the same name in the files |
| `There is no .xlsx file in the folder branches.` | `Open every` found nothing to read | put the files there, or correct the folder and the extension |
| `branches/summary.xlsx would be read by 'Open every .xlsx in branches' in the next run.` | the result is saved into the folder that is read | save it in another folder |
| `The When line is not understood: ...` | the time does not fit one of the four patterns | write one of the patterns in the message, for example `every Monday at 09:00` |
| `The step 'Draft email' is missing fields: subject.` | a field is not written | add the missing field below the step |
| `It is written like this: Total <column> by <column>, ... as <new-column> ...` | a line that does not fit the pattern | use the pattern shown |
| `There is no column 'X'.` | the name is wrong, or the column was dropped after `Total` | get the name with `kostur columns`; add it to the `by` list |
| `The column 'X' is date; 'over' is used only on a number column.` | wrong operator or value | `before`/`after` for dates, `over`/`under` for numbers |
| `The column 'X' has values of different types: ...` | a number and a text together in Excel | fix the named line in Excel |
| `'and' and 'or' on one line can be read in two ways. Use parentheses and write either: ...  or: ...` (K114) | `and` and `or` without parentheses | copy the one that is meant |
| `After 'or' a complete condition is needed, with a column and a word such as 'is': Bursa. ...` (K112) | `City is Van or Bursa` | `City is any of Van, Bursa` |
| `Every row meets this condition: ...` (K314) | `City is not Van or City is not Bursa` | `City is none of Van, Bursa` |
| `'Van' is a value and also the name of a column. ...` (K315) | `City is Van` in a table with a column `Van` | `[Van]` for the column, `"Van"` for the value |
| `The column 'Paid Amount' is number and the column 'City' is text. ...` (K303) | two columns of different types are compared | compare columns of the same type |
| `There is no column 'X'.` after `over`, `under`, `before`, `after` and similar words | a word there is the name of a column | a number, a date or an existing column |
| `After 'in' one of these is written: ...` (K203) | `Date in December`, `Date in last 2 months` | a period of the list, or `Date from 01.12.2026 and Date until 31.12.2026` |
| `'end of last month' is not a day that can be written. ...` (K203) | `Date before end of last month`, `last day of next month` | `last day of last month` or `last day of this month`; a text in quotes, a column in brackets |
| `'is not in' cannot be written. ...` (K203) | `Keep Date is not in last month` | `Remove Date in last month` |
| `'1250,50' can be one number or two. ...` (K109) | a comma without a space in `is any of` | `1250.50` for one number, `1250, 50` for two |
| `The name 'Check in' contains the word 'in'. If it is the name of a column, write [Check in].` (K107) | a word of the language in a name | write the name in brackets |
| `Write '1250.50' instead of '1.250,50'; in a task the decimal sign is a point.` | Turkish number format | a point for the decimal |
| `X is written here, but the Use line 4 says 'as input'. ...` (K316) | a step saves a file that is only for reading, or opens one that is only for writing | correct the role in `Use`, or the file in the step |
| `The Use line ends with a comma, but nothing follows. ...` (K104) | the last comma is too much, or the next line does not start with spaces | remove the comma or indent the next line |
| `X could not be written; if the file is open, close it and try again. ... The old result is still there: X.` (K503) | the file is open in Excel, or the folder cannot be written to | close it and run the task again; nothing is lost |
| `The old X could not be moved to the folder 'old', so nothing was written. ...` (K503) | the folder `old` cannot be made or written to | correct the folder, or write `as output replacing old` if no copy is needed |
| `X is not allowed; add X to the Use line.` | the file or `Send email` is not permitted | add it to `Use` if the person approves |
| `Sending needs approval; add: Ask me before Send email` | `Ask me` is missing | `Ask me before Send email`. Only for a small message to known addresses, and only if the person wants it: `Send without asking   email, at most 20` |
| `'Send email' is on the line 'Ask me' and on the line 'Send without asking'. Delete it from one of them.` (K319) | the task says two different things | keep `Ask me`, unless the person wants it to go out without a question |
| `It is written like this, with the largest number of messages for one run: ...` (K104) | the limit is missing on the line `Send without asking`, or it is 0 | `Send without asking   email, at most 20` |
| `A second run on the same day sends everything again, and nobody is asked. Write instead: ...` (U02) | `every time` together with `Send without asking` | `once per <column> every 1 days` |
| `X is a file this task reads and cannot be written over. Give it another name.` | `Save` writes to the source | give another file name |
| `The column 'X' already exists; give it another name.` | `Add` or `Choose` uses an existing name | give a new name |
| `Rounding is written like this, with 0 to 6 places: ...` (K203) | `rounded 2`, `round to 2`, `rounded to 2 places`, `rounded to 7`, or no comma before it | `Add ratio: Paid / Amount * 100, rounded to 2` |
| `', rounded to 2' is written only in Add. ...` (K203) | rounding at the end of `Total`, `Summarize` or another step | a step of its own: `Add average 2: average, rounded to 2` |
| `Only a number can be rounded, but X is date. ...` (K305) | rounding of a date or a text | delete `, rounded to 2` |
| `The last line of a Choose step must be "<template>" otherwise.` | there is no default value | add `"..." otherwise` |
| `A line of Choose begins with a text in quotes, such as "paid", or with a number.` (K203) | `paid when ...`, `5% when ...` | `"paid" when ...`, `0.05 when ...` |
| `'rate' gets the number 0.05 and the text "none". ...` (K303) | numbers and texts in one `Choose` | a number on every line (`0 otherwise`) or quotes on every line |
| `The column 'Paid' is number, but "0" is text. ...` (K303) | `Fill` with a value of another type | `Fill Paid with 0`; for a text column `"0"` |
| `'-' cannot be done between date and number: Due Date - 3. For days write: ...` (K305) | the word `days` is missing | `Due Date - 3 days` |
| `The column 'Due Date' is date; write 'latest' instead of 'highest'.` (K303) | `highest` and `lowest` are for numbers, `latest` and `earliest` for dates | `Keep latest Due Date per Customer` |
| `The result needs a name: Total Amount by City as Amount` (K203) | `Total`, `Average` or `Count` without `as` | use the line in the message; the name after `as` is yours to choose |
| `Write one line for each result below Summarize ...` (K203) | nothing stands below `Summarize`, or the lines begin with a capital letter | `total Amount as Debt`, indented and in lowercase |
| `The name 'X' is given twice; ...` (K308) | two lines of `Summarize` have the same name after `as` | give one of them another name |
| `'as' comes last: ...` (K203) | `Total Amount as Debt by City` | use the line in the message |
| `Write 'per' instead of 'by': ...` (K203) | `Keep highest Amount by Customer` | `Keep highest Amount per Customer` |
| `'2 weeks' cannot be written. ...` (K203) | only days can be added to a date | `Due Date + 14 days` |
| `'month of' needs a date column; ...` (K303) | `month of` or `year of` a text or a number | look whether the dates in the file are real dates |
| `'Step' is used only in a .lib file.` | a library word in a task | move the definition to a `.lib` file |
| `The library does not know the column 'Paid'; ...` (K611) | a `.lib` file uses a column of the data that it was not given | add a parameter `paid  column`, write `paid` in the library and `paid  Paid` in the task |
| `A library opens no file. ...`, `A library saves no file. ...` (K612) | `Open`, `Match` or `Save` with a file in a `.lib` file | write this line in the task, before or after the step of the library |
| `'Overdue' works on a table that is open already. ...` (K204) | a library step is the first step of the task | write `Open <file>` above it |
| `A name in a library has only the letters a-z and A-Z: ...` (K602) | a name of your data, or a text without quotes, in a `.lib` file | a parameter for the column; quotes around the text |
| `Line 12 (collection.lib, line 8): ...` | the error is inside the library | look at the fields in the call first, then at the `.lib` file |

## Warnings

They begin with `U` and do not stop the task.

| Message | Cause | Fix |
|---|---|---|
| `Months are not equally long, so 'in last 30 days' ...` (U04) | `in last 30 days` in a task with `When every month` | `in last month` |
| `The task does not run on Saturday and Sunday, ...` (U04) | `is today` in a task with `When every weekday` | `When every day`, or `in last 3 days` |
| `'Send email' starts from zero: whoever got it before can get it again. At the last sending, on 2027-01-04, the task was called 'Reminder'. ...` (U05) | the name of the task, the `once per` column or `to` changed after something was sent | write the old one again, or go on if everyone should get it again |

## Found while computing

These depend on the data. The task stops before any file is written or any e-mail is prepared.

| Message | Fix |
|---|---|
| `The value M2 of 'Müşteri Kodu' is in more than one row: customers.xlsx row 3, customers.xlsx row 9.` | fix the duplicate record in Excel |
| `The value Demir Ltd of 'Müşteri' is in two rows (...). Join them into one row first: ...` (`once per`) | first combine with `Total ... by Müşteri, E-posta as ...` |
| `'a@x.com' and 'A@X.com' of 'E-posta' count as the same (...). Write them in the same way in the file; ...` | correct the spelling in the file, then combine as above |
| `'E-posta' is empty (customers.xlsx row 7), and 'Send email' needs it, so nothing was written or sent. ...` | `if empty  skip and tell me` below `Send email`, or fill the cell |
| `'Problem' no longer exists. ...` | the same line, next to the fields of `Send email` or `Draft email` |
| `'if empty' is written only under 'Send <channel>' or 'Draft <channel>'. ...` | `Remove E-posta is empty` before the other step |
| `invoices.xlsx has an Excel error in cell D17: #N/A` | fix the cell in Excel |
| `Division by zero: Total / Count (stock.xlsx row 17).` | first `Remove <column> is 0` |
| `column 'Kalem', row 3: the text has 40000 characters; one Excel cell holds at most 32767 characters.` (K503) | shorten the text, or limit the rows that are joined with `Keep`; the file was not written |

## Real sending (`Send email`)

| Message | What happened? | Fix |
|---|---|---|
| `... settings file is missing. ...` | nothing was done | put `email.toml` in the task folder: [libraries.md](libraries.md) |
| `... no password found for <user>. ...` | nothing was done | add the password to the Keychain with the command in the message |
| `... the connection dropped while sending to <address>; it is not known whether it arrived ...` | the earlier records were sent; about this one nobody knows | ask the person whether it arrived; the next run asks you |
| `... may have arrived already. Sending to <address> was interrupted on <date>, and nobody knows whether it arrived. Send again?` | an earlier sending was interrupted | `y` sends again. After `n` it asks whether it arrived: `y` counts it as sent, `n` asks again at the next run |
| `... the server refused the message to <address>: ...` | the earlier records were sent, this one did not arrive | remove the cause named in the message and run again |

## Later approval and scheduling

What the screen shows before each question is in [overview.md](overview.md#9-approving).

With none of these errors is the content that waits for approval applied.

| Code | What happened? | Fix |
|---|---|---|
| K510 | the task or a library it uses changed after the preparation | prepare again with `kostur prepare` |
| K511 | the file that stores what is waiting cannot be read | prepare again with `kostur prepare`; the damaged file is kept next to the new one, with `.damaged` at the end of its name |
| K512 | another `kostur` is running in the same folder | wait for it to finish; an approval question may have been left open |
| K503 (`schedule`) | the system did not accept the schedule | remove the cause named in the message and try again |

`approve` also says these; they are not errors:

| Message | What happened? | What to do |
|---|---|---|
| `This is from an older preparation, of <date>. The situation may have changed since then; ...` | the records were prepared earlier, were not approved, and are not in the last preparation | look whether they are still right, for example whether the invoice is still open; after `n` you are asked whether to delete them |
| `... records from <date> wait in their old form. ...` | the task changed after they were prepared | `y` deletes them; otherwise they stay. Whoever should still get the message is in the next preparation if the task still finds them |
| `Nobody has approved this step since the task was written or changed. ...` | the task has `Send without asking`, and this is the first time | read the screen; after `y` these addresses get it without a question |
| `Nobody has approved sending this to <address> yet. ...` | the address is new | look for a typing error in the address; `y` approves it from now on |
| `This run has ... records to send, and the task allows at most ... without a question. ...` | more than the limit | look why there are so many; if that is right, a higher limit in the task |
| `The last preparation failed, but something waits from before:` | the messages below it say why; the older records are still there | fix the task and prepare again; you can approve the older ones now |

## Notices

They do not stop the task; they are listed at the end with `!`:

- `No match in customers.xlsx for 1 of 7 rows: M5`: the row stays, and its new columns are empty. At most three values are named: `No match in payments for 346 of 1400 rows: 2026-00002, 2026-00007, 2026-00009 and 343 more`.
  To see all of them, write `Keep <new column> is empty` and `Show` below the `Match`
- `'E-posta' is empty, skipped (customers.xlsx row 7)`
- `the server did not accept the address <address>: ...` (`Send email`; tried again at the next run)
- `Sent before, skipped: 2 records (Demir Ltd, Kaya Ltd)`
- `3 rows were left out because 'Paid' is empty: invoices.xlsx rows 4, 7, 9. To keep such rows, write: Keep Paid is no or Paid is empty` (B08). If the rows
  are left out on purpose, say so and the notice goes: `Keep Paid is no and Paid is not empty`
- `'state' was chosen for 1 row although 'Paid Amount' is empty: ...` (B08): write a first line for them, `"not paid" when Paid Amount is empty`
- `2 rows were left out because 'Payment Date' is empty: ...` (B08) after `Keep latest Payment Date per Customer`: if that is right, write the shown line first
- `'Amount' is the same in several rows, so the rows higher in the table were taken. ...` (B10): to choose another one, `Sort` first
- `'rest' is empty in 2 rows because 'Paid Amount' is empty: ...` (B09): these rows are missing in a later `Total`
- `2 rows were left out of the total 'Debt' because 'Amount' is empty: ...` (B11) after `Total`, `Average` or a line of `Summarize`: if an empty cell means 0, write the shown `Fill` line first
