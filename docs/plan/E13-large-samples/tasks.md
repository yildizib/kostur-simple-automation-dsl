# E13 large-samples: tasks

## T01 next-step-after-sent
status: completed | issue: github#116 | branch: feature/E13-T01-next-step-after-sent | pr: #117 (fb87375) | depends: none
Goal: Who already got the e-mail of one step still gets the e-mail of the next step.
- [x] E13-T01-C1: A row that a `Send` leaves out only because it was sent before (B05) is still in the table of the next step; it is not sent again by the step that left it out.
- [x] E13-T01-C2: A row left out by `if empty` or because its address is not valid does not go on to the next step, as before.
- [x] E13-T01-C3: When a task with two `Send email` steps is interrupted at any point and run again, everyone gets both e-mails, and none a second time without a question; the separate calculation of E11 follows the new rule.
- [x] E13-T01-C4: The spec, the language documents and the AI guide say that a `Save` after a `Send` also holds the rows that were sent before.
Out of scope: A way to save only the rows sent today.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/libraries.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`

## T02 medium-samples
status: completed | issue: github#118 | branch: feature/E13-T02-medium-samples | pr: #119 (40b77fa) | depends: T01
Goal: A person reads two tasks of 30 to 40 lines from daily office work, each with a library of its own.
- [x] E13-T02-C1: The monthly sales report of the branches uses `Open every`, `file name as`, a period, `Summarize` and a library for shares, in both sets, and gives its kept result.
- [x] E13-T02-C2: The stock task proposes what to order from two files with `Match`, `Choose`, `Fill` and a library with a `yes/no` parameter, in both sets, and gives its kept result.
- [x] E13-T02-C3: Both tasks have 30 to 40 lines.
Out of scope: E-mail.
Documents: `samples/README.md`, `samples/`

## T03 large-collection
status: completed | issue: github#120 | branch: feature/E13-T03-large-collection | pr: #121 (5c8efed) | depends: T02
Goal: A person follows a weekly collection of a real size from the files to the approval.
- [x] E13-T03-C1: The task has 60 to 80 lines, reads at least three files, imports two or three libraries of its own folder, and is in both sets with its kept result.
- [x] E13-T03-C2: It shows degrees of delay, a summary for each representative, and e-mail after approval; a library has a `date` parameter.
- [x] E13-T03-C3: The approval screen shows warnings that the data causes: an empty address and a customer that is not found.
Out of scope: Changing the small `weekly-collection.task`.
Documents: `samples/README.md`, `samples/`

## T04 company-data
status: completed | issue: github#122 | branch: feature/E13-T04-company-data | pr: #123 (abcaf59) | depends: T03
Goal: The files of an invented company lie ready, and anyone can make them again.
- [x] E13-T04-C1: The script writes the files of 6 branches, invoices, payments, customers, products and targets for both sets; the same seed gives the same contents as the files in git.
- [x] E13-T04-C2: The sales of the branches together have 5,000 to 10,000 rows.
- [x] E13-T04-C3: The data has empty cells, names written in different ways, equal amounts and payments that fall short; a test finds each of them.
- [x] E13-T04-C4: Every address ends in `example.com`, and the English set has no Turkish word.
Out of scope: The tasks of the company.
Documents: `samples/README.md`, `samples/`

## T05 company-first-half
status: completed | issue: github#124 | branch: feature/E13-T05-company-first-half | pr: #125 (bfd2df1) | depends: T04
Goal: A person runs the first three tasks of the month end: sales of all branches, payments against invoices, overdue customers.
- [x] E13-T05-C1: The three tasks run in their order in both sets, each on the files written before it, and give their kept results.
- [x] E13-T05-C2: Each has 30 to 80 lines and imports a library; one library is used by at least two tasks, and one library calls another.
- [x] E13-T05-C3: A task started before the one it depends on stops, and the message names the missing file.
Out of scope: Targets and the report.
Documents: `samples/README.md`, `samples/`

## T06 company-second-half
status: completed | issue: github#126 | branch: feature/E13-T06-company-second-half | pr: #127 (57f4af1) | depends: T05
Goal: A person runs the last three tasks: profit of the products, branches and representatives against their targets, and the month report that goes out by e-mail after approval.
- [x] E13-T06-C1: The three tasks run after those of T05 in both sets and give their kept results.
- [x] E13-T06-C2: Each has 30 to 80 lines; the company has 4 to 5 libraries in all.
- [x] E13-T06-C3: The month report goes to each branch manager only after approval, and a second run on the same day sends nothing.
- [x] E13-T06-C4: The `README` of the company gives the order of the tasks, and what each reads and writes, as the tasks themselves say.
Out of scope: Documents from templates (E03).
Documents: `samples/README.md`, `samples/`

## T07 separate-calculation-and-findings
status: completed | issue: github#128 | branch: feature/E13-T07-separate-calculation-and-findings | pr: #129 (0796836) | depends: T06
Goal: It is proven that the numbers of the company are right, and known what the language lacks for such work.
- [x] E13-T07-C1: A calculation that uses nothing of `kostur/` gives the same rows and totals for every file that the company writes, in both sets; a changed number in any of them is found.
- [x] E13-T07-C2: The time of the six tasks is measured in a test, and its limit is 60 seconds.
- [x] E13-T07-C3: The language documents and the AI guide point to the large samples, and a task of the company is an example in `examples.md`, equal to its file.
- [x] E13-T07-C4: What the samples showed to be missing in the language is in `docs/SESSIONS.md` for the developer, each with the line that had to be written instead.
Out of scope: Changing the language for what was found.
Documents: `docs/language/examples.md`, `docs/language/overview.md`, `docs/language/libraries.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/SESSIONS.md`, `docs/README.md`, `samples/README.md`
