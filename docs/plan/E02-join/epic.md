# E02 join

Status: accepted (2027-01-01)

Issue: github#13

Goal: With `Join` a person sees all items of a customer in one text and can put them into an e-mail.

Out of scope: A separator of choice, the largest and the smallest value, the average.

## Epic criteria

- E02-C1: `Join` puts the 500 items of one customer into one text, and the draft e-mail of that customer shows every item on its own line, in the order of the file.
- E02-C2: The result of the sample tasks that came with 0.1.0 does not change.
- E02-C3: A joined text is written to Excel in full, or the task stops; no text is ever cut silently.

## Decisions

- Proof of the epic criteria: the tests of T04 carry E02-C1 and E02-C2, a test of T05 carries E02-C3.
- `Join` writes numbers, dates and yes/no as an e-mail text does (spec 6.4, on screen): `12.500,50`. A joined text is there to be read, not to be calculated with.
- `Join` takes a column of any type, a mixed one too; the result is always Text.
- If all values of a group are Empty, the result is Empty, so that a `Problem ... is empty` line catches it.
- A value that occurs in two rows is written twice; `Join` does not remove duplicates.
- An Excel cell holds at most 32,767 characters. The driver of today cuts the rest without a word; `Join` makes long texts common, so this epic corrects it.
- The unstable test found in E01 is corrected in T01: it compares two Excel files byte by byte, but the files hold the time at which they were written.
- All content of the repository is English, except the Turkish part of `README.md` (developer, 2027-01-01). The documents are converted before `Join`, so that its documents are written once.
- `docs/dil/spec_tr.md` is deleted in T03: `docs/dil/spec.md` is binding, and a translation would double the work of every change (developer, 2027-01-01).
- The messages of the program and the sample tasks become English too (developer, 2027-01-01), in an epic of their own: it touches what users of 0.1.0 see. Until then new messages and samples follow the Turkish ones around them.
- The proofs and the locked criteria of E01 stay in Turkish: they are a record and are never edited by hand.

## Change log

- 2027-01-01: T06: The developer approved adding T06: the tests that carry the epic criteria were missing
