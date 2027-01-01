# E11 sending-and-approval

Status: accepted (2027-01-01)

Issue: github#95

Goal: A person sees in the task whether an e-mail is a draft or is really sent, approves it on a screen that shows the risks first, and can let a small daily report go without a question.

Out of scope: Attachments (E04); other channels than e-mail; leaving one person out on the approval screen.

## Epic criteria

- E11-C1: For at least 500 generated courses of several days, with preparing, approving, refusing and sending without a question, who gets which e-mail on which day equals a separate calculation that does not use the code of `kostur/`.
- E11-C2: Wherever sending is interrupted, no e-mail goes out a second time without a question that says it may have arrived already.
- E11-C3: Every form that no longer works (`Import email`, `Import smtp`, the step `Email`, `Problem`, a `Send email` that does not say how often) is refused with a message that says what to write.
- E11-C4: Every new pattern is in `spec.md`, in the language documents, in the AI guide and in a sample of `samples/en/` and of `samples/tr/`; every example parses and every sample gives its kept result.
- E11-C5 [manual]: The developer reads the approval screen of a sample with warnings and says that a person who does not program can decide with it.

## Decisions

- Proof of the epic criteria: the tests of T09 carry E11-C1 to E11-C4; E11-C5 is looked at with the screen of T06.
- The rules are those of `docs/SESSIONS.md`, 2027-01-01 13:54, 14:01, 14:20 and 15:06; where they differ, the later one counts. Each task writes them into `spec.md` first, then into the code.
- Each task also changes the language documents, the AI guide and both sets of samples for what it adds, so that nothing shows a form that no longer works.
- The core knows `Send` and `Draft`, not the word `email`: the channel comes from an installed library, as the file types do since E10-T03.
- `Draft email as <file>` follows the rules of `Save` for an existing file: it is asked about, or kept in `old` with `as output`.
- No test sends an e-mail; the tests use the server in `tests/smtp_server.py` on the same computer.

Proposed with this plan and approved by the developer on 2027-01-01:

- `Send without asking` also holds when a person starts the task with `run`: the line means the same everywhere.
- The approval screen shows one full example; the answer `list` shows all records before the question is asked again.
- A message whose sending was interrupted is noted before it is handed over; afterwards it waits with the remark that it may have arrived, also in automatic sending.
- The warning about a lost history comes not only for a changed task name, but for everything that starts the history from zero: another `once per` column or another `to`.
- A history file of 0.1.0 is not read as empty, because everyone would be sent to again: the task stops and the message says what to do.

## Change log
