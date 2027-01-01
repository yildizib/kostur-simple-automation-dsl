# E02 join: tasks

## T01 stable-test
status: completed | issue: github#14 | branch: feature/E02-T01-stable-test | pr: #15 (c36da53) | depends: none
Goal: The result of the tests does not depend on the second at which a file is written.
- [x] E02-T01-C1: The test passes when the Excel file of `hazirla` and `onayla` is written at another time than the one of `calistir`.
- [x] E02-T01-C2: The comparison finds a single cell that differs between the two files.
Out of scope: The behaviour of Koştur; the time inside an Excel file.
Documents: none

## T02 english-project-documents
status: completed | issue: github#17 | branch: feature/E02-T02-english-project-documents | pr: #18 (a10fd49) | depends: T01
Goal: Whoever works on the project reads its rules, decisions and plan in English.
- [x] E02-T02-C1: A test fails when a project document has Turkish prose; code, names in backticks and a written list of exceptions are left out.
- [x] E02-T02-C2 [manual]: No decision, reason or open question was lost in the translation.
Out of scope: The Turkish part of `README.md`; the proofs and locked criteria of E01; the old chat transcript in `docs/superpowers/brainstorm/`; file names, so that links keep working.
Documents: `AGENTS.md`, `docs/README.md`, `docs/MEMORY.md`, `docs/SESSIONS.md`, `docs/product.md`, `docs/architecture/adr/`, `docs/plan/plan.md`, `docs/superpowers/plans/`, `docs/superpowers/specs/`

## T03 english-language-documents
status: completed | issue: github#19 | branch: feature/E02-T03-english-language-documents | pr: #20 (880015d) | depends: T02
Goal: Whoever writes a task, a person or an AI, learns the language from English documents.
- [x] E02-T03-C1: The test of T02 covers the language documents, the AI guide and the README files of `samples/` and `libs/` too.
- [x] E02-T03-C2: Every example in the documents still parses and still equals the sample it shows.
- [x] E02-T03-C3: `docs/dil/spec_tr.md` is gone, and no file of the project links to it.
Out of scope: The rules of the language; file names, so that links keep working.
Documents: `docs/dil/spec_tr.md` (deleted), `docs/dil/tanim.md`, `docs/dil/fiiller.md`, `docs/dil/kutuphaneler.md`, `docs/dil/hatalar.md`, `docs/dil/ornekler.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/README.md`, `libs/README.md`

## T04 join-verb
status: completed | issue: github#22 | branch: feature/E02-T04-join-verb | pr: #23 (40e48fd) | depends: T03
Goal: With `Join <column> by <column>, ...` a person collects all rows of a group in one text and puts it into an e-mail.
- [x] E02-T04-C1: One row per group remains, with only the `by` columns and the joined column; the values are in row order, each on a new line.
- [x] E02-T04-C2: An Empty cell is skipped; if all values of a group are Empty, the result is Empty.
- [x] E02-T04-C3: Numbers, dates and yes/no are written in the `Format` in effect, as in the text of an e-mail.
- [x] E02-T04-C4: A missing column is K301, a column listed twice or both joined and grouped is K308, a line that does not fit the pattern is K203.
- [x] E02-T04-C5: The new sample `samples/eposta/kalem-listesi.task` writes one draft per customer with the list of their items.
Out of scope: A separator of choice, removing duplicates, an option to sort; writing to Excel.
Documents: `docs/dil/spec.md`, `docs/dil/fiiller.md`, `docs/dil/ornekler.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/README.md`

## T05 long-text-in-excel
status: completed | issue: github#24 | branch: feature/E02-T05-long-text-in-excel | pr: #25 (9893515) | depends: T04
Goal: A joined text can be read line by line in Excel and is never written in part.
- [x] E02-T05-C1: If a text of more than 32,767 characters would go into an Excel cell, the task stops and the file is not written; the message names the column and the row.
- [x] E02-T05-C2: A cell with line breaks is shown line by line in Excel, and reading it again gives the same text.
Out of scope: Splitting a long text over several cells; csv files.
Documents: `docs/dil/spec.md`, `docs/dil/hatalar.md`, `docs/dil/kutuphaneler.md`

## T06 epic-criteria-tests
status: completed | issue: github#26 | branch: feature/E02-T06-epic-criteria-tests | pr: #27 (a2f0ec3) | depends: T05
Goal: Every criterion of epic E02 has a test that carries its ID, so `devflow epic verify` can show it.
- [x] E02-T06-C1: A test named for each of E02-C1, E02-C2 and E02-C3 exists and passes; the test of E02-C2 compares the kept results of the samples of 0.1.0 with their digests.
Out of scope: Any change of the language or of the samples.
Documents: none
