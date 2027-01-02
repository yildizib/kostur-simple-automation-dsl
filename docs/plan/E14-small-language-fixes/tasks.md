# E14 small-language-fixes: tasks

## T01 rounding
status: completed | issue: github#133 | branch: feature/E14-T01-rounding | pr: #134 (d1955d8) | depends: none
Goal: A person says in the line of a calculation to how many places its result is rounded.
- [x] E14-T01-C1: `Add <name>: <calculation>, rounded to <n>` with n from 0 to 6 rounds the finished result half up, also for negative numbers; the parts of the calculation are not rounded.
- [x] E14-T01-C2: Empty stays Empty, and a calculation without `rounded to` gives the same result as before.
- [x] E14-T01-C3: A wrong number of places, `rounded` without `to`, rounding of a text or a date, and `rounded to` in another step are refused, and the message shows what to write.
- [x] E14-T01-C4: `explain` says in a sentence that the result is rounded, and a column with a comma in its name still works in brackets.
Out of scope: Rounding in `Total`, `Average` and `Summarize`.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`, `docs/SESSIONS.md`, `samples/README.md`

## T02 short-match-notice
status: completed | issue: github#135 | branch: feature/E14-T02-short-match-notice | pr: #136 (96bbcc5) | depends: T01
Goal: A person sees at once how many rows found nothing, and the notice does not hide the others.
- [x] E14-T02-C1: The notice says for how many of how many rows nothing was found; up to three values are all named.
- [x] E14-T02-C2: With more than three values the first three are named, in the order of the table, and the number of the others.
- [x] E14-T02-C3: A value that stands in several rows is named once and its rows are all counted; an empty cell is named with its place.
- [x] E14-T02-C4: `try`, `run` and the approval screen show the same notice.
Out of scope: The notices of other steps.
Documents: `docs/language/spec.md`, `docs/language/errors.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`

## T03 last-day-of-month
status: in_progress | issue: github#137 | branch: feature/E14-T03-last-day-of-month | pr: | depends: T02
Goal: A month end gives the same delays on whatever day it runs.
- [ ] E14-T03-C1: `last day of last month` and `last day of this month` are dates everywhere where `today` is one: in a condition, a calculation and a parameter of a library step.
- [ ] E14-T03-C2: The day is right for every month, also in a leap year and at the turn of the year, and counts from the fixed day of the run.
- [ ] E14-T03-C3: `explain` and `try` show the real day.
- [ ] E14-T03-C4: Another form, such as `last day of next month`, `first day of last month` or `end of last month`, is refused, and the message shows the forms that exist.
- [ ] E14-T03-C5: A column that is named exactly like one of the forms is written in brackets, as for `today`.
Out of scope: The first day of a month; the last day of a week or a year; `next month` after `in`.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`, `samples/README.md`

## T04 every-month
status: planned | issue: | branch: | pr: | depends: T03
Goal: A monthly e-mail goes out once in every calendar month, however late the one before was sent.
- [ ] E14-T04-C1: `once per <column> every month` sends again when the planned day is in a later calendar month than the planned day of the last send, and not in the same month.
- [ ] E14-T04-C2: Waiting preparations, unclear records and the approval screen follow the same rule, also over the turn of the year.
- [ ] E14-T04-C3: Changing `every <n> days` to `every month` or back does not send again what the new rule holds back.
- [ ] E14-T04-C4: `every 1 month`, `every months`, `monthly` and the like are refused, and the message shows the forms that exist.
- [ ] E14-T04-C5: `explain` and the approval screen say the rule in a sentence.
Out of scope: Every week or every year; a day of the month in the `Send` line.
Documents: `docs/language/spec.md`

## T05 excel-format
status: planned | issue: | branch: | pr: | depends: T04
Goal: An Excel file that is written looks as the imported format says.
- [ ] E14-T05-C1: With an imported `Format` a date in an Excel file is shown in its order and with its separator; it stays a real date.
- [ ] E14-T05-C2: With an imported `Format` yes and no are written with its words.
- [ ] E14-T05-C3: Without an imported `Format` the file is the same as before.
- [ ] E14-T05-C4: A file that was written is read again with the same values, with and without `Import en-us`.
Out of scope: The number format of a cell, which Excel takes from the computer.
Documents: `docs/language/spec.md`

## T06 samples-and-proof
status: planned | issue: | branch: | pr: | depends: T05
Goal: The month end of the company uses the new forms, and it is proven that they are right.
- [ ] E14-T06-C1: The samples of the company use every new form, in both sets, and the separate calculation still equals every row and total.
- [ ] E14-T06-C2: The findings in `docs/SESSIONS.md` say which of them are solved and with which line.
- [ ] E14-T06-C3: At least 500 generated cases compare rounding, the last day of a month and monthly sending with a calculation that does not use the code of `kostur/`.
- [ ] E14-T06-C4: Every new form is in the language documents, the AI guide, the release note and a sample of both sets, and a test looks for it.
Out of scope: The reading test and the last check of the documents (E12).
Documents: `docs/SESSIONS.md`
