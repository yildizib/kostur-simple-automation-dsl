# E11 sending-and-approval: tasks

## T01 send-email
status: completed | issue: github#96 | branch: feature/E11-T01-send-email | pr: #97 (5faeca0) | depends: none
Goal: A person reads in the step itself that an e-mail is really sent.
- [x] E11-T01-C1: `Send email` with `to`, `subject` and `body` really sends, without an `Import`; it is named as `Send email` in `Use` and in `Ask me   before Send email`.
- [x] E11-T01-C2: `Import smtp` is refused, and the message shows the lines to write instead.
- [x] E11-T01-C3: A `Send email` that is missing in `Use` or has no `Ask me` line is refused by `check`, also when a step of a library sends.
- [x] E11-T01-C4: Settings, password and server certificate work as before; no message, waiting file or history holds the password.
- [x] E11-T01-C5: The word of a channel comes from an installed library; the core does not name e-mail.
Out of scope: `Draft email` (T02); `Send without asking` (T08).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/language/verbs.md`, `docs/language/libraries.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `libs/README.md`, `samples/`

## T02 draft-email
status: completed | issue: github#98 | branch: feature/E11-T02-draft-email | pr: #99 (610937f) | depends: T01
Goal: A person tries out the e-mails of a task without sending anything and sees where the drafts are.
- [x] E11-T02-C1: `Draft email` shows the drafts on the screen, asks nothing, needs no `Ask me` line and sends nothing.
- [x] E11-T02-C2: `Draft email as <file>` writes the drafts to a file named in `Use`; for an existing file the rules of `Save` hold.
- [x] E11-T02-C3: With a `When` line a `Draft email` without a file is refused by `check`.
- [x] E11-T02-C4: `Import email` and the step `Email` are refused, and the message shows the line to write instead.
- [x] E11-T02-C5: A step of a library may draft, but names no file.
Out of scope: The note about people who were really sent to (T03).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/language/examples.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/language/libraries.md`, `docs/language/verbs.md`, `docs/MEMORY.md`, `docs/architecture/adr/0003-optional-attachment.md`, `libs/README.md`, `samples/`

## T03 repeat-rule
status: completed | issue: github#100 | branch: feature/E11-T03-repeat-rule | pr: #101 (5284d7a) | depends: T02
Goal: A person reads in the task how often somebody may get the same e-mail, and nobody gets it more often.
- [x] E11-T03-C1: `Send email` needs `once per <column>`, `once per <column> every <n> days` or `every time`; without one it is refused, and the message shows the three forms.
- [x] E11-T03-C2: `once per` and `every time` at `Draft email` are refused; a draft keeps no history and gives the same result every time.
- [x] E11-T03-C3: `a@x.com` and `A@X.com` are one person, in one run and in the history, also for an address with the letter `I`.
- [x] E11-T03-C4: The history holds the address of every real sending, also with `every time`; a draft to somebody this task really sent to says on which day.
- [x] E11-T03-C5: A history file of 0.1.0 stops the task, sends nothing, and the message says what to do.
Out of scope: Which day counts and a changed name (T04).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/libraries.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`, `samples/`

## T04 history-corrections
status: completed | issue: github#102 | branch: feature/E11-T04-history-corrections | pr: #103 (4c42496) | depends: T03
Goal: A late approval, a changed name or an interruption makes nobody skipped or sent to twice unnoticed.
- [x] E11-T04-C1: `every <n> days` counts from the day planned in `When`, also when the computer prepared later or the approval came later; without a `When` the day of the preparation counts.
- [x] E11-T04-C2: When the name of the task, the `once per` column or `to` changed so that the history starts from zero, `check`, `try` and the approval say so and name the old one.
- [x] E11-T04-C3: A message is noted before it is handed over; after an interruption at any point it is asked about with the remark that it may have arrived, and is not sent by itself.
- [x] E11-T04-C4: A message the server refused clearly is not noted as sent and can be sent again.
Out of scope: Taking over an old history under a new name.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/libraries.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`

## T05 if-empty
status: completed | issue: github#104 | branch: feature/E11-T05-if-empty | pr: #105 (a07e6fd) | depends: T02
Goal: A person reads at the e-mail itself what happens when a value is missing.
- [x] E11-T05-C1: `if empty   skip and tell me` leaves out every row with an empty value used in `to`, `subject`, `body` or `once per`, and names the row and the column in a notice.
- [x] E11-T05-C2: `if empty   stop`, and no `if empty` at all, stop the task before anything is written or sent; the message names the row and the column.
- [x] E11-T05-C3: `if empty` works the same at `Send email` and `Draft email` and is refused everywhere else.
- [x] E11-T05-C4: `Problem` is refused, and the message shows the `if empty` line to write instead.
Out of scope: A general `if`.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/libraries.md`, `docs/language/errors.md`, `docs/language/examples.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`, `docs/architecture/adr/0002-document-as-column.md`, `samples/`

## T06 approval-screen
status: completed | issue: github#106 | branch: feature/E11-T06-approval-screen | pr: #107 (a9af35f) | depends: T04, T05
Goal: A person sees the risks first and can decide without knowing the task by heart.
- [x] E11-T06-C1: The screen shows in this order: what will happen and how many, the warnings, who is included with the filters, one full example, the question; without warnings that part is missing.
- [x] E11-T06-C2: Rows left out by `if empty`, addresses never sent to before, a lost history and a value of more than 10 times the median are among the warnings.
- [x] E11-T06-C3: The example is the most unusual record, and the screen says why it was chosen.
- [x] E11-T06-C4: `list` shows every record with its address and then asks again; only `y` or `yes` approves, an empty Enter does not.
- [x] E11-T06-C5: Every effect has its own question; `run` and `approve` show the same screen.
Out of scope: Leaving one person out on the screen.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/verbs.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`

## T07 waiting-side-by-side
status: completed | issue: github#108 | branch: feature/E11-T07-waiting-side-by-side | pr: #109 (78c520a) | depends: T06
Goal: A new preparation loses nothing that still waits for an answer.
- [x] E11-T07-C1: With `once per` a new record takes the place of the waiting one with the same key, and the others keep waiting.
- [x] E11-T07-C2: A record of an older preparation that is not in the new one is asked about separately, with its date and the warning that the situation may have changed.
- [x] E11-T07-C3: With `every time` both preparations wait and are asked about separately, each with its date; of a `Save` only the newest version of a file waits.
- [x] E11-T07-C4: When the task changed in between, the older records cannot be approved; the screen says how many there are and asks whether to delete them, and nothing is deleted without a yes.
- [x] E11-T07-C5: A failed preparation is told and deletes nothing that waits; an interruption while the waiting file is written loses no record.
Out of scope: Keeping the prepared files of more than one `Save`.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`

## T08 send-without-asking
status: completed | issue: github#110 | branch: feature/E11-T08-send-without-asking | pr: #111 (da5b0e0) | depends: T07
Goal: A small daily report goes out by itself, and only because the task says so.
- [x] E11-T08-C1: A task that sends has either `Send without asking   email, at most <n>` or `Ask me   before Send email`; neither, both, or a missing limit is refused by `check`.
- [x] E11-T08-C2: The first run asks, and so does the first run after the task or one of its libraries changed.
- [x] E11-T08-C3: Later only addresses that a person approved for this task are sent to; a new address waits, and the others go out.
- [x] E11-T08-C4: With more than `<n>` e-mails in one run nothing is sent and everything waits.
- [x] E11-T08-C5: A record of an older preparation is never sent without a question.
- [x] E11-T08-C6: `check` warns about `every time` together with `Send without asking` and suggests `once per <column> every 1 days`.
- [x] E11-T08-C7: After every automatic run the person is told how many were sent, to whom, and what waits; a failure is told too.
Out of scope: A setting for all tasks; a limit for each day.
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/language/libraries.md`, `docs/language/verbs.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/MEMORY.md`, `docs/architecture/adr/0005-send-without-asking.md`, `README.md`, `samples/`

## T09 separate-calculation-and-documents
status: planned | issue: | branch: | pr: | depends: T08
Goal: It is proved for the whole epic that nobody gets a wrong e-mail, a second one, or one without permission.
- [ ] E11-T09-C1: The generated courses cover both ways of repeating, late preparations and approvals, refusals, changed tasks, new addresses, the limit, and addresses in different case; each is counted, and none is missing.
- [ ] E11-T09-C2: The generated courses equal a separate calculation (E11-C1), and sending stopped at every point sends nothing twice (E11-C2).
- [ ] E11-T09-C3: Every old form gives its message (E11-C3), and every new pattern is in the documents, the AI guide and the samples of both sets (E11-C4).
- [ ] E11-T09-C4: No document describes the old rules for sending, drafts or waiting approvals.
Out of scope: The last review of all documents (E12); new large samples (E13).
Documents: `docs/language/spec.md`, `docs/language/overview.md`, `docs/language/errors.md`, `docs/language/examples.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `docs/release-notes/0.2.0.md`, `docs/language/libraries.md`, `libs/README.md`, `README.md`, `docs/language/verbs.md`, `docs/MEMORY.md`, `docs/product.md`
