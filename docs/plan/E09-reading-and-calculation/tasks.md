# E09 reading-and-calculation: tasks

## T01 conditions
status: completed | issue: github#57 | branch: feature/E09-T01-conditions | pr: #58 (361f32c) | depends: none
Goal: A person writes and reads a condition with several parts in one line, without guessing how the parts belong together.
- [x] E09-T01-C1: `and` and `or` work on one line; when they are mixed without parentheses, `check` refuses the line and shows both ways to write it.
- [x] E09-T01-C2: `at least` and `at most` include the number itself.
- [x] E09-T01-C3: `is any of a, b` and `is none of a, b` work for text, numbers, dates and yes/no; `is any of 1250,50` is an error that suggests `1250.50`.
- [x] E09-T01-C4: An `or` that every row meets, such as `Şehir is not Aydın or Şehir is not İzmir`, is refused, and the message suggests `is none of`.
- [x] E09-T01-C5: A bare name with one of the new words is refused with the spelling in brackets, such as `[Check in]`.
- [x] E09-T01-C6: `explain` tells every new condition in a sentence, with the parentheses of the task.
Out of scope: Comparing two columns (T02); periods (T03).
Documents: `docs/language/spec.md` (also 16.8: the promise of compatibility goes), `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `samples/`

## T02 comparing-columns
status: completed | issue: github#59 | branch: feature/E09-T02-comparing-columns | pr: #60 (91b1899) | depends: T01
Goal: A person compares two columns of the same row, and the program never guesses whether a word is a value or a column.
- [x] E09-T02-C1: After `over`, `under`, `at least`, `at most`, `before` and `after` the name of a column is the column: `Ödenen under Tutar`.
- [x] E09-T02-C2: After `is` and `is not` a column takes brackets: `Teslim Şehri is [Fatura Şehri]`.
- [x] E09-T02-C3: A bare word that is both a value and the name of a column, after `is` and in `Add`, is refused by `check`, which asks for brackets or quotes.
- [x] E09-T02-C4: Comparing columns of different types is K303, with both types in the message.
Out of scope: Calculations inside a condition; the meaning of `[name]` in a library (E10).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T03 periods
status: completed | issue: github#61 | branch: feature/E09-T03-periods | pr: #62 (6f3ba68) | depends: T02
Goal: A person writes "last month" once, and the task is right every month without a change.
- [x] E09-T03-C1: `in last week`, `in last month`, `in last year`, `in this month`, `in last <n> days` and `in next <n> days` choose the days that the spec names, also at the change of a month, a year and in a leap year.
- [x] E09-T03-C2: `from <date>` and `until <date>` include the day; `before` and `after` do not.
- [x] E09-T03-C3: `explain` and `try` show the real first and last day of every period.
- [x] E09-T03-C4: `check` warns about `in last 30 days` in a monthly task and about `is today` with `every weekday`, and suggests the line to write.
- [x] E09-T03-C5: A period on a column that is not a date is K303.
Out of scope: The days of `once per ... every <n> days` (E11); hours.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T04 notices-for-empty-cells
status: completed | issue: github#63 | branch: feature/E09-T04-notices-for-empty-cells | pr: #64 (33825a5) | depends: T03
Goal: No row disappears without a word because a cell is empty.
- [x] E09-T04-C1: `Keep` and `Remove` give a notice that names the rows an empty cell decided about, and suggests a line such as `Keep Paid is no or Paid is empty`.
- [x] E09-T04-C2: No notice is given when the task itself says what happens to the empty ones.
- [x] E09-T04-C3: `Choose` gives the notice when a cell used in one of its conditions is empty.
- [x] E09-T04-C4: `Add` names the rows that could not be calculated and the column that was empty.
- [x] E09-T04-C5: With many rows the notice gives their number and the first ones, and it is shown by `try`, `run` and `prepare`.
Out of scope: The place of the notices on the approval screen (E11); the notices of summaries and of `Keep ... per ...`, which come with their tasks.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `tests/expected/`, `samples/`

## T05 fill-and-calculate
status: completed | issue: github#65 | branch: feature/E09-T05-fill-and-calculate | pr: #66 (4c24b1d) | depends: T04
Goal: A person fills empty cells, gives a rate by a condition and calculates with dates, each in one line.
- [x] E09-T05-C1: `Fill <column> with <value>` fills only the empty cells; a value of another type than the column is K303.
- [x] E09-T05-C2: `Choose` with unquoted numbers gives a number column that can be calculated with; numbers and texts in one `Choose` are an error.
- [x] E09-T05-C3: `month of <column>` gives `2027-03` and `year of <column>` gives the year; sorting by them follows the calendar.
- [x] E09-T05-C4: A date plus or minus `<n> days` gives a date; without the word `days` the line is refused with the right spelling.
Out of scope: Plus or minus months; filling with the value of another column.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T06 keep-per-group
status: completed | issue: github#67 | branch: feature/E09-T06-keep-per-group | pr: #68 (544c08e) | depends: T05
Goal: A person keeps the highest, newest or first row of each customer in one line.
- [x] E09-T06-C1: `Keep highest`, `lowest`, `latest`, `earliest` and `first ... per <column>` keep one row of each group, with all its columns and in the order of the table.
- [x] E09-T06-C2: `Keep <n> highest <column>` works for the whole table and with `per` for each group; a group with fewer rows keeps them all.
- [x] E09-T06-C3: On a tie the row that is higher in the table is taken, and a notice says so.
- [x] E09-T06-C4: A row whose value or group is empty is not chosen and is named in a notice.
- [x] E09-T06-C5: `highest` on a date or `latest` on a number is refused with the right word.
Out of scope: Choosing by two columns at once.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T07 named-totals
status: completed | issue: github#69 | branch: feature/E09-T07-named-totals | pr: #70 (a796a31) | depends: T06
Goal: The result of a total, an average or a count has the name that the person gives it.
- [x] E09-T07-C1: `Total`, `Average` and `Count` need `as <new-column>`; without it the message shows the complete line to write.
- [x] E09-T07-C2: Without `by` the whole table gives one row, also for an empty table.
- [x] E09-T07-C3: Empty cells are left out of a total and an average and are named in a notice; `Count` counts rows.
- [x] E09-T07-C4: A new name that is among the groups is K308.
- [x] E09-T07-C5: Every sample, every document and the AI guide use the form with `as`, and the numbers in the kept results of the samples do not change.
Out of scope: Several summaries at once (T08).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/language/examples.md`, `docs/language/libraries.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `README.md`, `samples/`

## T08 summarize
status: completed | issue: github#71 | branch: feature/E09-T08-summarize | pr: #72 (642cf69) | depends: T07
Goal: A person gets the total, the average, the newest date and the number of rows of each customer in one step.
- [x] E09-T08-C1: `Summarize by <column>, ...` with lines `total`, `average`, `highest`, `lowest`, `latest`, `earliest` and `count as` gives one row per group with the named columns in the order of the lines; without `by` it gives one row.
- [x] E09-T08-C2: Each line gives the same value as the verb or the choice that does it alone.
- [x] E09-T08-C3: A name given twice, a line of the wrong type and a `Summarize` without lines are refused, each with the line it is about.
- [x] E09-T08-C4: Empty cells follow the rules of T07, and the notice names the line they belong to.
Out of scope: The median; a text joined inside `Summarize`, for which there is `Join`.
Documents: `docs/language/spec.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/`

## T09 comparison-and-epic-criteria
status: completed | issue: github#73 | branch: feature/E09-T09-comparison-and-epic-criteria | pr: #74 (9744830) | depends: T08
Goal: The new language is compared with a separate calculation, and every criterion of the epic has a test that carries its ID.
- [x] E09-T09-C1: The comparison generates its tasks from a fixed seed, in small, medium and large sizes, with empty cells, ties and Turkish names; a wrong result prints the task and its data.
- [x] E09-T09-C2: A test named for each of E09-C1 to E09-C4 exists and passes.
- [x] E09-T09-C3: A test takes the list of verbs and patterns from `spec.md` and fails when one is missing in `verbs.md`, the AI guide or one of the two sets of samples.
Out of scope: New syntax; the trial of the AI guide with an AI (E12).
Documents: docs/language/verbs.md, docs/skills/writing-kostur-tasks/SKILL.md, samples/README.md
