# Session notes

The newest session is on top. The decisions in force are listed in [MEMORY.md](MEMORY.md).

## 2027-01-02 02:47: handover, where the work stopped

**State at that time.** E13 `large-samples` was finished but not accepted, and no code of the next epic was written.

**Since then, on the same day:** the developer accepted E13, and it is merged into `develop`. The developer approved the plan of E14 and answered all four questions below as proposed; plan, criteria and decisions are in `docs/plan/E14-small-language-fixes/`, and where they differ from this note, they count.

**Next steps, in this order**

1. The developer runs `devflow epic accept` in a terminal of their own. The manual criterion E13-C5 asks about the reading test; about `samples/tr/ofis/haftalik-takip.task` the developer said that it reads as nicely as a sentence.
2. The agent records the acceptance, pushes, runs `devflow epic close`, checks the CI of `develop` and deletes the merged branches.
3. The developer answers the four questions below and approves the plan of E14. Only then is it written into `docs/plan/` and T01 started.
4. After E14: E12 `samples-guide-and-page` (its plan is shown first), the reading test with 3 to 5 people who do not program, release 0.2.0 by the developer, then E03 to E07 in 0.3.0.

**Decided by the developer:** five of the eight findings below (1, 3, 4, 5 and 8) are solved in 0.2.0, with the wordings in the table of T01 to T05. They are in [MEMORY.md](MEMORY.md).
Findings 2, 6 and 7 are not in 0.2.0: the share of the whole table, bringing spellings of a name together, `by` and `in` inside a name.

**Plan as it was proposed: E14 `small-language-fixes`, between E13 and E12**

| Task | What it brings |
|---|---|
| T01 rounding | `Add Reached: Sales / Target * 100, rounded to 2` |
| T02 short-match-notice | `No match in incoming payments for 346 of 1400 rows: 2026-00002, 2026-00007, 2026-00009 and 343 more` |
| T03 last-day-of-month | `last day of last month` as a date value; `explain` and `try` show the real day |
| T04 every-month | `Send email once per E-mail every month` |
| T05 excel-format | with `Import en-us`, dates and yes/no in Excel follow that format |
| T06 samples-and-proof | the samples of the company use the new forms; the separate calculation and the findings are updated |

Every task changes `spec.md` first, then the code and tests, the language documents, the AI guide and both sets of samples.

- E14-C1: in at least 500 generated cases rounding, the last day of a month and monthly sending equal a separate calculation that does not use the code of `kostur/`.
- E14-C2: tasks without the new forms give the same results as before, except for the notice of `Match` and the Excel format with `en-us`.
- E14-C3: every new form written wrongly is refused with a message that says what to write.
- E14-C4: every new form is in `spec.md`, the language documents, the AI guide and a sample of both sets, and every sample runs.
- E14-C5 [manual]: the developer reads the month end report and says that a person who does not program understands it.

The tests of T06 carry E14-C1 to E14-C4.

**Questions to the developer** (answered: all four as proposed)

1. How is a half rounded? Proposal: half up as in Excel and as on the screen (6.4), `2.345` becomes `2.35`; 0 to 6 places; Empty stays Empty.
2. What does `every month` mean? Proposal: the calendar month of the planned day (13.3). Sent on 25 January, it goes out again on 1 February, but not twice in February.
3. When is the notice of `Match` shortened? Proposal: up to three rows are all named; with more, the first three and the number of the others. The same on the approval screen.
4. Is `last day of this month` added too? Proposal: yes, and no other form.

**To keep in mind for E14**

- `test_e13_t07_c4` requires that every line quoted after "Written instead" below is in the samples. T06 changes some of these lines, so the test and the findings change with it.
- `every <n> days` is read and stored in `steps.py`, `ast.py`, `bind.py`, `calls.py`, `effects.py`, `history.py`, `pending.py`, `program.py` and `approval.py`; T04 touches all of them.
- Numbers are calculated half to even with 28 digits (`values.py`), only the screen rounds half up. The Excel driver writes its date format and `evet`/`hayır` itself (18.2).

**Small open points, not decided:** `this week`, `this year` and `next month` are not in the language; an error in a `when` line of `Choose` is shown at the line of `Choose`; messages say "1 rows" and "1 drafts".
For E12: `coding-standards.md` still says that messages are Turkish, `docs/README.md` says "13 verbs", and the head of `SKILL.md` quotes old Turkish errors and file names.

## 2027-01-02: what the large samples showed

For the developer, to be talked over; nothing of it is decided and the language was not changed. Nine tasks of 30 to 65 lines were written in each language (E13).
The results are right: a separate calculation gives the same rows for every file of the company. These are the places where the language made the task longer or its result less readable.

1. **Nothing rounds.** A percent or an average goes into a csv file with up to 28 digits, such as `90.05772368421052631578947368`, and into an Excel cell with 16.
   Written instead: `Add percent: amount / sum * 100`, and the digits stay. A reader would expect `90.06`.
2. **The share of the whole table needs a trick.** `Total ... as` without `by` leaves one row, which `Match` cannot join to the others, because there is no common column.
   Written instead: `Add everything: "all"`, a column with the same word in every row, only to group by it.
3. **`Match` warns about what is normal.** An invoice without any payment is no mistake, but every one of them is listed in a notice, 346 invoices in the company, and hides a notice that matters.
   Written instead: `Fill Received with 0`, which says what the gap means, but the notice stays.
4. **There is no last day of last month.** `before last day of last month` is not understood, so the month end must run on the first day or its delays grow.
   Written instead: `on today`, and the hope that the task runs on time.
5. **`once per` counts only in days.** "Once for each month" cannot be said.
   Written instead: `once per E-mail every 20 days`, and a comment that explains it.
6. **Ways of writing a name are not brought together.** `STORE` and `store`, or a payer written in capitals, cannot be made one. `Count by Channel` gives four rows for two channels.
   Written instead: `Match with payments so far by Invoice No`, so that the number counts and the name is left out of the work.
7. **A name cannot hold `by` or `in`.** `Call it sales by branch` is K107, although it is how a person would name the table.
   Written instead: `Call it branch sales`.
8. **Excel files are always Turkish in their dates and yes/no.** With `Import en-us` too, a date cell gets the format `DD.MM.YYYY` and yes/no becomes `evet` or `hayır` (`spec.md` 18.2).
   Written instead: `Only Invoice No, Customer, Representative, Due Date, Days Late, Degree, Open Amount`, which leaves yes/no columns out; the format of the date cannot be changed.

The long numbers (1) and the long notice (3) are what a reader meets first; the developer may want to look at these two before the reading test.

## 2027-01-01 15:06: simulation of the new grammar

Continues 14:01. Nothing is implemented; the spec and the code were not changed. A small model of the decided grammar was written outside the repository and
run on 1000 generated cases: 600 tasks (small, medium, large with libraries) compared with a separate calculation, 200 on calendar and approval, 200 on
column names and values. Of the 600 tasks 304 were right, 208 stopped with an error, 62 were wrong with a notice and 26 were wrong silently. The cases were
chosen by hand, so these are not error rates of real work. With the proposals in the model and the tasks rewritten to use them, all 600 were right.

**Decided by the user**

- `Choose` gives the same notice as `Keep` when a cell used in a condition is empty. Until now such a row silently got the `otherwise` text. New verb
  `Fill <column> with <value>`, such as `Fill Ödenen with 0`, for the person who wants empty cells counted as zero.
- A bare word that is both a value and the name of a column is not guessed: `check` asks for brackets. `Add Kopya: No` wrote `hayır` in every row although
  the file has a column `No`; `[No]` is the column. This extends the rule for the word after `is` to calculations.
- A new preparation does not replace what still waits for approval; it is added next to it. This changes `spec.md` 12.4. The rules are below, under "Waiting approvals".
- `every <n> days` counts from the day planned in `When`, not from the day of the preparation. This replaces the decision of 13:54: a computer that slept on
  Monday and prepared on Tuesday skipped the next Monday (6 to 11 weeks of 52 in the model). Without a `When`, the day of the preparation still counts.

**Libraries, decided by the user**

- Only the columns named by the task leave a library step. A column the library adds for itself is removed when the step ends, so the same step can be called
  twice (today: K307, confirmed with the present code).
- In a library `[name]` is the parameter too, so `Keep left is [right]` compares two column parameters. The old meaning, the real column of that name,
  goes: a library does not know real column names (`spec.md` 16.5).
- A library opens no files. `Open` and `Match` with a file are written in the task, where the reader sees them; the library works on the table it is given.
  Accepted cost: the `Match` line is repeated in every task. A step of a library can no longer be the first step of a task (`spec.md` 10.2, 16.5). A table
  that the library itself named with `Call it` may still be opened inside it.

**Missing needs, decided by the user**

- `Choose` may give numbers: an unquoted number is a real number (`0.05 when Tutar over 10000`, `0.03 otherwise`), so it can be calculated with. All
  results of one `Choose` are numbers or all are texts; a mixture is an error.
- `month of <date column>` and `year of <date column>` in `Add`: `Add Ay: month of Tarih` gives `2027-03`, so years do not mix and sorting is right.
- A date plus or minus days: `Vade - 3 days`, `Tarih + 30 days`. The word `days` is required.
- `from <date>` and `until <date>` include the day itself; `after` and `before` stay as they are and do not include it.

**Waiting approvals, decided by the user**

- With `once per`, a new record takes the place of the waiting one with the same key; the others keep waiting.
- A person who waits from an older preparation and is not in the new one is asked about separately, with the date and a warning that the situation may have
  changed: the person may have paid meanwhile, or may be missing only because the day changed, and the tool cannot know which. In automatic sending
  such a person is never sent to without a question.
- With `every time` it cannot be known which records are the same: both preparations wait and are asked about separately, each with its date.
- For `Save`, only the newest version of the same file waits.
- If the task changed in between, the older records cannot be approved, as today (K510), but they are not deleted silently: the screen says how many
  records wait in their old form and asks whether to delete them.

**Drafts, decided by the user**

- `Draft email` keeps no history, so a second run shows the same drafts again. `once per` and `every time` are written only with `Send email`.
- A person who was really sent to by this task is shown in the draft with a note, such as "sent on 4 January". To be settled when it is planned: a draft has no
  `once per` column, so the history of real sending has to hold the address too.

**Small corrections, decided by the user**

- `Open every .xlsx in ...` skips the lock files of Excel (`~$...`).
- `is any of 1250,50` is an error that suggests `1250.50`, not a list of two numbers.
- `check` warns about `in last 30 days` in a monthly task and suggests `in last month`; it also warns about `is today` with `every weekday`, because the records
  of the weekend are never reported.
- In automatic sending the approved addresses are sent to and only a new address waits. This replaces the rule of 14:20 that a new address makes the whole
  run ask. The limit `at most <n>` stays: above it nothing is sent and everything waits.

The waiting rules, the list error, the two warnings and the rule for new addresses were not tried in the model.

**Long lines and column names**

- Decided by the user: a `Use` line that ends with a comma goes on in the next line.
- Found in the simulation, not decided: the new words (`in`, `at`, `as`, `per`, `and`) inside a column name need brackets, `[Check in]`, `[Amount per Unit]`. Proposal: the
  error message suggests the spelling with brackets.

**Stopped here at the user's request.** All findings of the simulation except the one above are decided. Not chosen yet: a reading test with 3-5 people who do not program
(suggested first), or planning the decisions as an epic. Not tried: the decisions made after the simulation, the new grammar in the real code, real Excel files.

## 2027-01-01 14:01: choosing rows per group

Continues 13:54. Nothing is implemented; the spec and the code were not changed.

**Decided by the user**

- The three steps for a new need, with the condition of at least three kinds of office work, are in [MEMORY.md](MEMORY.md).
- `Keep` can choose rows per group; no `Sort` is needed before it:

| Pattern | Keeps |
|---|---|
| `Keep highest Amount per Customer`, `Keep lowest Amount per Customer` | the row with the highest or lowest value of each customer |
| `Keep latest Date per Customer`, `Keep earliest Date per Customer` | the newest or oldest row of each customer |
| `Keep first per E-mail` | the row that is on top of the table at that moment; removes repeated rows |
| `Keep 3 highest Amount per Customer` | the three highest rows of each customer; the number comes before the word |
| `Keep 10 highest Amount` | the ten highest rows of the whole table |

- Empty cells: the rule stays (`Keep Paid is no` leaves out a row whose `Paid` is empty), but not silently. A notice names the rows and suggests a
  line, such as `Keep Paid is no or Paid is empty`. It is shown among the notices and on the approval screen. No notice if the task itself says
  what happens to the empty ones. The same holds for `Remove`, which keeps such rows, and for a row whose value or group is empty in `Keep ... per ...`.

- The `Use` line stays, and says what a file is for: `collection.xlsx as output`, `invoices.xlsx as input`. Replacing it with `May read`, `May write`
  and `May send` was rejected.
- The `Ask me` line stays.

**Was open, now decided**

- Ties in `Keep ... per ...`: the row that is higher in the table at that moment is taken and the person is told.

**Answers of 14:20**

- The roles in `Use` are optional: none, some or all files may have one (`invoices.xlsx, customers.xlsx, collection.xlsx as output, Send email`).
  Without a role, a file works as it does today.
- Additional requirement of the user: full UTF-8 support. Turkish must work in the names given in a task, in messages, file names, data and the column
  names of Excel files. The spec (section 1) and the samples in `samples/tr/` already cover this; every new piece of syntax must keep it, with tests in Turkish.
- Libraries written in Koştur (`.lib`) are ASCII. Only their messages and other texts for the person may be in the person's own language.
- A library uses only the columns it is given as a parameter or creates itself; any other column name is an error of `check`, which suggests adding a
  parameter. The data is bound where the library is used: the task writes `odendi  Ödendi`, the library knows only `odendi`. Today
  `samples/tr/kütüphane/lib/rapor.lib` and `samples/en/library/lib/report.lib` break this rule.
- The `Problem` section goes; the send step gets the field `if empty` instead, with `skip and tell me` or `stop`. It covers every value used in the
  message, not one named column, and belongs to its own step. Without it the task stops, as today. Skipped rows are named with the empty column, among the
  notices and on the approval screen. `if empty` exists only in this place; it is not a general `if`.
- Periods in conditions: `in last week`, `in last month`, `in this month`, `in last year`, `in last 30 days`, `in next 7 days`. Rules: `last month` is the
  calendar month before this one; a week starts on Monday; `last <n> days` and `next <n> days` are `n` days and both include today (on 1 January,
  `next 7 days` is 1-7 January); the tool always shows the real dates; in a scheduled task the dates count from the day of the preparation.
- Comparing two columns: after `under`, `over`, `at least`, `at most`, `before` and `after` a column is written plainly (`Ödenen under Tutar`). After `is`
  and `is not` a column takes brackets (`Teslim Şehri is [Fatura Şehri]`), because a plain word there is a value. If a plain word after `is` is also the name of a
  column, `check` does not guess; it asks for brackets or quotes. A row with one of the two columns empty is not chosen and is named in a notice.
- Summaries: `Total <column> by <column>, ... as <new-column>`, `Average ... as ...` and `Count by ... as ...`; `as` is required. Without `by`, the whole
  table gives one row (`Total Tutar as Genel Toplam`). Several summaries at once are written with `Summarize by <column>, ...` and one line for each:
  `total`, `average`, `highest`, `lowest`, `latest`, `earliest` with a column and `as`, and `count as <new-column>`. Empty cells are not counted as zero:
  they are left out of totals and averages and named in a notice; `count` counts rows.
- Confirmed from 13:54: `Draft email` and `Send email`; `Draft email as <file>`, with the file required when there is a `When`; `every time`; `is any of a, b` and
  `is none of a, b`; an error for an `or` that every row meets, such as `Şehir is not Aydın or Şehir is not İzmir`.
- The approval screen also shows the filters that were applied, next to the message: a message can say "your overdue debt" while a filter has left out part of it.
- Order of the approval screen: what will happen and how many, the warnings, who is included (the filters), one full example, the question. Rules: the warnings
  are on top, and that part is missing when there are none; the first example is the most unusual record; an empty Enter is not an approval, `y` is written;
  every effect (e-mail, file) has its own question. A value more than 10 times the median is shown as unusual.
- Left for later: leaving one person out on the approval screen. No one has needed it yet, and an exception is better written in the task (`Remove ...`),
  where everybody sees it.
- Opening several files, one below the other: `Open izmir.xlsx, aydın.xlsx` and `Open every .xlsx in şubeler`, which is also how `Use` names them. Rules: the
  column names must be the same, else the task stops and says what differs in which file; the file name can become a column (`, file name as Şube`); the opened
  files are listed; an empty folder is an error.
- From here on the language is tested with real office work, without adding anything new.

**Test, round 1** (on paper, nothing was run)

- Partial payments: with an empty `Ödenen`, `Tutar - Ödenen` is empty and the customer who paid nothing disappears from the total. Decided: a notice names every
  row that could not be calculated and the empty column. The skill file gets the right pattern: add up `Tutar` and `Ödenen` first, subtract after.
- A monthly task with `every 30 days` skips March, because 1 February to 1 March is 28 days. Decided: `check` warns when the days do not fit the `When` line.
- `Sort` followed by `Keep first per ...`: `first` is the row on top of the table at that moment, not the first row of the file.

**Test, round 2: permission, schedule and automatic sending together**

- An automatic task stopped on the second day, because `Save` asks when the file exists. Decided: `as output` in `Use` is the permission to write, so nothing
  is asked; without it `Save` asks as today. By default the old file is not lost: it is renamed with the date (`YYYY.MM.DD`) and a new one is written.
- The old file moves to the subfolder `old` and gets the day it was written, not the day of the move: `old/özet 2027.01.04.xlsx`. A second one of the same
  day becomes `özet 2027.01.04 (2).xlsx`. The subfolder keeps `Open every .xlsx in ...` from reading old copies. `özet.xlsx as output replacing old` keeps no
  copy. Another date pattern is left for later.
- Automatic sending goes only to addresses approved before for this task; a new address makes the run ask, so a typing error in the data does not send
  company data to a stranger.
- `check` warns about `every time` in automatic sending, because a second run on the same day sends again, and suggests `once per <column> every 1 days`.
- The file types of the tool (`.xlsx`, `.csv`) are recognised from the extension; `Import excel` and `Import csv` need not be written.
- Sending without a question is possible, but only with its own line: `Send without asking   email, at most 20`. A task that sends has either this line
  or `Ask me   before Send email`; with neither, `check` gives an error. Safeguards: the limit is required, and above it nothing is sent and everything
  waits for approval; the first run asks, and so does the first run after the task changed; the result is reported. This replaces the decision
  that a scheduled run never sends: it does not send unless the task says so.

## 2027-01-01 13:54: answers of the user on the language

Continues the proposals of 13:35. Nothing is implemented; the spec and the code were not changed.

**Decided by the user**

- `and` and `or` may stand on the same line; when they are mixed, parentheses are required. This answers the question of 13:35.
- `Draft` needs no approval. Where its output goes must be clear; by default it prints on the screen.
- The wording `once per <column>` and `once per <column> every <n> days` stays. It may be improved later if needed.
- `Send` must say how often it may repeat; writing nothing is an error.
- The three problems of the code review (2026-12-31 20:49) will be fixed: days count from the day of the preparation, an e-mail address ignores
  case, and a changed task name gives a warning instead of silently starting the history from zero.
- Compatibility with older tasks does not matter; the new version is published directly. The promise in `spec.md` 16.8 has to go.

**Proposed here, confirmed later (14:01)**

- Verb and channel together, `Draft email` and `Send email`, so that other channels can follow.
- `Draft email as <file>` writes to a file, which is named in `Use`; an existing file is asked about before it is written over. With `When`, the file is required.
- `every time` as the third form of the repeat rule of `Send`.
- `is any of a, b` and `is none of a, b`; an error for `X is not a or X is not b`, which is always true.

## 2027-01-01 13:35: proposals for a more readable language

**Status: to be discussed with the user.** The user finds every proposal below right in principle, but none is a decision yet; the code, the spec
and the other documents were not changed. The proposed syntax is a draft and does not work today.

**Starting point, stated by the user:** the readers range from office workers to managers and do not program. The grammar stays English. A task must
be easy to understand when read, but the language must not be simpler than the work needs.

| Wanted | Today | Proposal |
|---|---|---|
| unpaid **and** more than 60 days late | `Keep Paid is no`, then `Keep days late over 60` | `Keep Paid is no and days late over 60` |
| 500 or more | `Remove Amount under 500` | `Keep Amount at least 500` (and `at most`) |
| the invoices of last month | two `Keep` lines with fixed dates, changed by hand every month | `Keep Date in last month` |
| paid less than invoiced | `Add missing: Invoice Amount - Paid Amount`, then `Keep missing over 0` | `Keep Paid Amount under Invoice Amount` |
| total debt of each customer | `Total Amount by Customer`; the result column is still called `Amount` | `Total Amount by Customer as Debt` |
| average of each customer | `Count`, `Call it`, `Total`, `Match` and `Add`, with the file opened twice | `Average Amount by Customer as Average Amount` |
| draft of an e-mail | `Import email` and the step `Email` | `Draft email` |
| e-mail that is really sent | `Import smtp` and the step `Email` | `Send email` |

**Questions to discuss**

- May `and` and `or` stand on the same line? The suggestion is no: people read "A and B or C" in different ways, so a mixed condition takes a second `Keep`.
- `Draft email` / `Send email`, or only `Draft` / `Send`? How are they written in `Use` and `Ask me`?

## 2026-12-31 20:49: findings of the code review

**Status: to be discussed with the user.** None of them is decided; the code, the spec and the other documents were not changed.

**Problems tried out and confirmed in memory**

1. **A late approval makes the next week skip.** With `When every Monday` together with `every 7 days`, the work prepared on Monday 4 January was
   approved on Wednesday 6 January; in the preparation of 11 January, 5 days counted as passed and the person was skipped with B05. The history
   records the day of the approval, not the day of the preparation. `samples/eposta/haftalik-tahsilat.task` has the same pattern.
2. **When the name of a task changes, its sending history starts from zero.** When the name `Reminder` became `Reminders`, the same people were
   sent to again. `spec.md` 13.3 states this as a rule, but no warning was found in `tanim.md` or in the skill file.
3. **`once per` is case-sensitive.** `a@x.com` and `A@X.com` counted as two people, and both were sent to. In the language, `is` ignores case.

**Questions to discuss**

- Should "7 days" count from the day of the approval or from the day of the preparation? The review suggests the day of the preparation, because
  a late approval then does not affect the weekly rhythm.
- The person who reads speaks Turkish and does not program, but the task is in English. What does the person approve: the task or the output of `acikla`?
- A task that runs without errors but means the wrong thing (a wrong filter, a wrong sentence) depends only on the attention of the person. Can the tool help here?
- There is no "last month" and no e-mail attachment; monthly reports may need them. Should they be added?

## 2026-12-31: the design of the language and its documents

**Done**

- The prototype `tarif.py` was examined. Three known problems: errors are seen late, `Save` can write over the source file, and
  `once per` misses a repetition within the same run.
- The documents of the language were written: definition, verbs, libraries, errors, examples and the AI skill file.
- The binding spec was written in English (`spec.md`), a Turkish version was kept for a while and deleted in E02-T03.
- The design was renewed for the structure with libraries.

**Changed on the way**

- Excel, CSV and e-mail left the core and became libraries. The line `Email x to y` became a form with fields.
- The model `Type/Effect/Format/Recipe` was simplified to `Step` and `File`; `Apply` was removed.
- For masking and regex, the libraries `Mask`, `Rewrite` and `Extract`, the parameter type `pattern` and the verb `Only` were added.

- For the writing of numbers and dates that changes by region, the definition `Format` was added (`tr`, `en-us`).
- `Keep a is x and b is y` is now an error (K112); before, it was silently compared with the text.
- Grammar, AST and syntax patterns became English in all documents.

**Code: phase 1 finished**

- `kostur/`: values, regional format, reading of names and texts, conditions and calculation, the parser of `.task` and `.lib`.
- The tests read the tables 17.1, 17.2, 17.3 and 17.6 directly from `spec.md`; all examples in the documents are parsed.
- To run them: `.venv/bin/pytest`

**Code: phases 2-6 finished**

- The parser was split into modules, every core verb moved into its own file (`kostur/verbs/`).
- Library loading, checking, the engine, approval, sending history and the commands were written; the standard libraries are in `libs/<name>/` (Python package `kostur_libs`).
- `samples/`: 14 tasks and 3 libraries in six categories; the tests run all of them.
- The weekly collection sample gave exactly the row counts and the two drafts of spec 17.4.
- A trial with 12,000 corrupted tasks showed no crash. A csv task with 50,000 rows took about 1 second.
- The csv separator is now found from the file (`;`, tab, `,`); when writing, it follows the regional format.

**Real e-mail: `smtp`**

- `libs/smtp/` was written; the settings are in the file `eposta.toml`, the password is in the Keychain or in `KOSTUR_SMTP_SIFRE`.
- `prepare` and `drafts` were added to the driver contract (spec 16.6); the histories of drafts and real sending were separated.
- The tests use a small server with TLS that is opened on this computer. It has not yet been tried with a real mail server and a real Keychain entry.

**Test of all samples together**

- `tests/test_samples.py` compares the output and the written files of every sample with `tests/expected/`.
- Every verb and every ready library must have a sample; this check found that `Remove` and `tr` were missing, and `stok-degeri.task` was added.

**The AI skill file was tested**

- Two agents that did not know the project wrote the same 7 new requests using only the skill file; the results were compared with a separate calculation: sonnet 7/7, haiku 6/7.
- The only mistake of haiku came from the sentence "there is no average" in the file; a recipe for the average was added.
- The test also found a bug of the interpreter: `Rewrite ... with ""` emptied the whole column.

**Approval later and scheduling**

- `hazirla`, `onayla`, `bekleyenler` (`kostur/pending.py`, `kostur/approval.py`) and `zamanla` (`kostur/scheduler/`: `launchd.py`, `systemd.py`) were written; `When` was fixed to four patterns.
- An approval was cut off with `SIGKILL` between two records; the second approval processed only the remaining record.
- 664 tests pass on macOS; on Linux 663 pass and 1 test that is specific to macOS is skipped.
- Linux was tried with a real `systemd` (Debian container): it prepared on time; it worked in a folder with a space, `%`, `$`, a quote and Turkish letters
  in its name; it did a missed run once when the session was opened; scheduling again did not make up for a past time; removing it left no file.
- On macOS the entry was installed and removed; started with `launchctl kickstart`, the preparation worked correctly. **It did not start by itself on time:** two trial
  entries installed at the same moment that only run `touch` did not start either, so the cause is not Koştur but the `launchd` of that computer. The session had been open for 26 days.

**The AI skill file was tested a second time**

- Haiku got 4/5 on 5 new requests: it wrote the `Ask me` line before `Do`, and `kontrol` caught this with K103. For "500 and above" it also wrote `499.99`.
- The order of the sections, a recipe for "and above" with `Choose` and a recipe for dropping repeated rows were added to the guide. Another haiku agent wrote 4 of 4 new tasks correctly.

**Preparing the release and the project page**

- `README.md` (Turkish, English), the Apache 2.0 license, GitHub CI and `install.sh` were added. Installing with `curl`, running it again and `uv tool install` were tried in a clean home directory.
- The project page is on the branch `gh-pages`: https://ibrahimyildiz.dev/kostur-simple-automation-dsl/. HTML, CSS and JavaScript written by hand; no build step, the fonts are in the branch.
- The commands and sample outputs on the page depend on `main`: if `samples/` or the name of a command changes, the page must be updated too.

- At the top of the site, five tasks advance by themselves in tabs; this stops when the person steps in. The tables (`tasks.js`) were taken from the step outputs of the interpreter.

**Second trial of `launchd`**

- With `kickstart`, the preparation and then the approval worked correctly. The run by calendar (20:55) again did not start (`runs = 1`, only the start by hand). The computer had not been restarted; the temporary entry was deleted.

**Release 0.1.0 was published**

- PR #1 (`develop` → `main`) was merged after CI passed, the tag `v0.1.0` and the GitHub Release were published: https://github.com/yildizib/kostur-simple-automation-dsl/releases/tag/v0.1.0
- The package in the release is the same as the one tried in the CI run of `main`. `install.sh` and installing from the package were tried in a clean environment. It was not published on PyPI.
- It went out without confirming the start on time on macOS; the release note says so.
- The addresses on the site and in the README point to `main`.

**Next (waiting for a decision):** repeating the `launchd` trial after the session is opened anew, the Windows scheduler, a single message with a real mail server, the WebAssembly trial.

**Known limits**

- The header is the fullest text row among the first 10 rows. If a header cell is empty and the first data row is all text, the data row can be taken for the header.

**Not tried**

- Starting by itself by calendar was not confirmed on macOS. That the notifications appear on the screen was not confirmed on either system.
