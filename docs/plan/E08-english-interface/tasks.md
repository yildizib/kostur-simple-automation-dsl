# E08 english-interface: tasks

## T01 check-messages-english
status: completed | issue: github#30 | branch: feature/E08-T01-check-messages-english | pr: #31 (01338e8) | depends: none
Goal: Every message that a task meets before it runs, a parse or check error, is English.
- [x] E08-T01-C1: The message of each K1xx, K2xx and K3xx error that the parser, the checks and the library reader raise is English, with the same code and the same place in the text.
- [x] E08-T01-C2: A test fails when a string of the modules `lines`, `parser`, `check`, `bind`, `expr`, `calls`, `steps`, `values`, `schema`, `table`, `library`, `library_parser` and `kostur/verbs/` has a Turkish letter.
Out of scope: Messages of the run and of the commands; the names of commands, files and settings.
Documents: `docs/dil/hatalar.md` (the rows of the check phase)

## T02 run-messages-english
status: completed | issue: github#32 | branch: feature/E08-T02-run-messages-english | pr: #33 (0731510) | depends: T01
Goal: What a person reads while a task runs, and the explanation of a task, is English.
- [x] E08-T02-C1: The messages of K4xx and K5xx errors, of the questions before sending, of the approval, of the list of waiting work and of the trace are English.
- [x] E08-T02-C2: `explain` describes every verb in English sentences; the words of `Format` (`evet`, `hayır`) are data and stay.
- [x] E08-T02-C3: The test of T01 covers every module of `kostur/` except `cli.py`.
Out of scope: Help text and names of commands; settings.
Documents: `docs/dil/hatalar.md` (the rest of the rows), `docs/dil/fiiller.md` (no change: it does not quote the sentences of `explain`)

## T03 english-commands
status: completed | issue: github#34 | branch: feature/E08-T03-english-commands | pr: #35 (0bf7638) | depends: T02
Goal: A person types English commands and reads English help and output.
- [x] E08-T03-C1: `kostur` knows `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`, with the options `--notify` and `--watch`.
- [x] E08-T03-C2: An old command such as `dene` ends like any unknown command, with no hint of the new name.
- [x] E08-T03-C3: Help, prompts and every line of output of `kostur/cli.py` are English.
Out of scope: The settings and the scheduler.
Documents: `docs/dil/spec.md` (the commands), `docs/skills/writing-kostur-tasks/SKILL.md`, `samples/README.md`

## T04 english-settings-and-scheduling
status: completed | issue: github#36 | branch: feature/E08-T04-english-settings-and-scheduling | pr: #37 (4a3800c) | depends: T03
Goal: The settings, the outbox and the scheduled jobs carry English names and speak English.
- [x] E08-T04-C1: The settings are read from `email.toml` with the keys `server`, `port`, `security`, `user`, `sender`, and the password from `KOSTUR_SMTP_PASSWORD`; the old file and variable are not read.
- [x] E08-T04-C2: The outbox is `outbox.csv`; a file `giden.csv` is not used.
- [x] E08-T04-C3: The launchd and systemd jobs, their labels, their files and the lines of `kostur prepare --list` are English and are made with the new command names.
- [x] E08-T04-C4: A missing or wrong setting is a message in English that names the setting by its new name.
Out of scope: Sending a real e-mail; the user's existing jobs, who schedule again (release note).
Documents: `docs/dil/spec.md`, `docs/dil/tanim.md`, `docs/dil/kutuphaneler.md`, `docs/dil/hatalar.md`, `docs/MEMORY.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `libs/README.md`, `samples/README.md`, `docs/architecture/adr/0003-optional-attachment.md` (names only)

## T10 english-internal-file-names
status: completed | issue: github#38 | branch: feature/E08-T10-english-internal-file-names | pr: #39 (2847368) | depends: T04
Goal: The files that Koştur keeps in the `.kostur/` folder of a task carry English names.
- [x] E08-T10-C1: The lock is `.kostur/lock`, the send history is `.kostur/sent.json`, the pending approvals are in `.kostur/pending/` and the scheduler log is `.kostur/scheduler.log`; the old names are not read or written.
- [x] E08-T10-C2: A test runs `prepare`, `approve` and `run` in a temporary folder and finds that no file or directory under `.kostur/` has a Turkish letter or an old name.
- [x] E08-T10-C3: The documents name the new files, and the release note of T08 lists the old and the new names.
Out of scope: Reading the old files of 0.1.0: a pending approval or a send history of 0.1.0 is not carried over, and the release note says so.
Documents: `docs/dil/spec.md` (the lock, the pending store, the send history)

## T05 english-library-names
status: completed | issue: github#40 | branch: feature/E08-T05-english-library-names | pr: #41 (e55d02e) | depends: T10
Goal: The standard libraries have English names and English text.
- [x] E08-T05-C1: The library `maskeleme` is `masking`, in `libs/`, in the entry points and in the tests; `import maskeleme` is an unknown library.
- [x] E08-T05-C2: The messages and comments of the drivers in `libs/` are English; `tr` and `en-us` keep their names and their Turkish and American data.
- [x] E08-T05-C3: The test of T01 covers `libs/`.
Out of scope: The library `turkish` of E05.
Documents: `docs/dil/kutuphaneler.md`, `docs/dil/spec.md` (the library names), `docs/dil/hatalar.md` (one message), `docs/dil/ornekler.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `libs/README.md`

## T06 english-sample-names
status: completed | issue: github#42 | branch: feature/E08-T06-english-sample-names | pr: #43 (64c5b25) | depends: T05
Goal: The samples, their data and their kept results have English names and English text.
- [x] E08-T06-C1: The folders of `samples/` and of `tests/expected/` are `basics`, `email`, `report`, `library`, `privacy`, `region` and `orders`, and every file inside has an English name.
- [x] E08-T06-C2: Every sample task, its column names in the data files and its comments are English.
- [x] E08-T06-C3: The result of every sample equals its kept result, after the words of the messages and the column names are renamed; the numbers and the drafts are the same.
Out of scope: New samples; the values in the data.
Documents: `samples/README.md`, `docs/dil/ornekler.md` (the examples equal the samples), `README.md`, `docs/README.md`, `docs/dil/spec.md`, `docs/dil/kutuphaneler.md`, `docs/dil/tanim.md`, `docs/skills/writing-kostur-tasks/SKILL.md`, `libs/README.md` (paths of the samples)

## T07 english-document-names
status: completed | issue: github#45 | branch: feature/E08-T07-english-document-names | pr: #44 (e33307b) | depends: T06
Goal: The documents and the folders of the project have English names, and every link finds its target.
- [x] E08-T07-C1: `docs/dil` is `docs/language`, and its files are `spec.md`, `overview.md`, `verbs.md`, `libraries.md`, `errors.md` and `examples.md`.
- [x] E08-T07-C2: A test finds every link of every document and of the code that points to a path, and all of them exist.
- [x] E08-T07-C3: No file or directory of the repository has a Turkish letter or a Turkish word in its name, except the closed record in `docs/plan/` and `docs/superpowers/brainstorm/`, listed in the test; the test holds the list of every old name of this epic (for example `dil`, `eposta`, `giden`, `kilit`, `maskeleme`, `hatirlatma`, `musteriler`, `gizle.lib`) and fails when one is found, also inside `.kostur/`, `samples/`, `libs/` and `tests/`.
Out of scope: The content of the documents, which is English already.
Documents: all that name a path: `AGENTS.md` (no change: devflow does not count this file; only its project line with the path of the spec was edited), `README.md`, `docs/`, `samples/README.md`, `libs/README.md`

## T08 epic-criteria-and-release-note
status: completed | issue: github#46 | branch: feature/E08-T08-epic-criteria-and-release-note | pr: #47 (f2b5764) | depends: T07
Goal: The epic criteria are proven by tests with their IDs, and a user of 0.1.0 learns what to change.
- [x] E08-T08-C1: A test named for each of E08-C1 to E08-C6 exists and passes.
- [x] E08-T08-C2: `docs/release-notes/0.2.0.md` lists every old name with its new one (commands, options, settings, variable, library, folders) and says: schedule again, rename the settings and the imports.
Out of scope: The release itself; the project page.
Documents: `docs/release-notes/0.2.0.md`, `README.md` (names only)

## T11 english-and-turkish-samples
status: completed | issue: github#48 | branch: feature/E08-T11-english-and-turkish-samples | pr: #49 (136dc73) | depends: T08
Goal: The samples are two complete sets, `samples/en/` fully English and `samples/tr/` fully Turkish.
- [x] E08-T11-C1: `samples/` holds `README.md`, `en/` and `tr/` only; the folders `basics`, `email`, `library`, `privacy`, `region` and `report` are in `samples/en/`, and the kept results are in `tests/expected/en/` and `tests/expected/tr/`.
- [x] E08-T11-C2: No file of `samples/en/` has a Turkish letter in its name, its text or its data: values such as names, cities and notes are English too.
- [x] E08-T11-C3: `samples/tr/` has a folder and a task for every one of `samples/en/`, with Turkish file names (at least one with a Turkish letter and at least one without), Turkish column names, Turkish messages and Turkish data.
- [x] E08-T11-C4: Every task of both sets passes `check`, `try` and `run`, and its screen output and written files equal the kept result; the date is 31.12.2026 and no e-mail is sent.
- [x] E08-T11-C5: The `region` sample of `tr` writes the Turkish format with `Import tr`; every sample of `en` writes the American format with `Import en-us`, so that no Turkish word such as `hayır` is written by the program; every core verb and ready library is in a sample of the two sets together (`tr` only in `tr`).
- [x] E08-T11-C6: `explain` prints the English word `then` where a `Choose` case is told, and no word of the program's own text is Turkish; a word a task or a data file holds is shown as it is.
Out of scope: New samples; a Turkish translation of the documents; the language keywords, settings and commands, which stay English in both sets.
Documents: `samples/README.md` (both sets, and a short `samples/tr/README.md`), `docs/language/examples.md` (the examples equal `samples/en/`), `docs/language/verbs.md` (no change: it does not quote the `explain` wording), `docs/release-notes/0.2.0.md` (paths `samples/en/...`), `README.md`, `docs/README.md`, `libs/README.md`, `docs/skills/writing-kostur-tasks/SKILL.md` (no change: it names no sample path), `.github/workflows/ci.yml` (no change unless it names a sample path)

## T09 english-project-page
status: cancelled | issue: | branch: | pr: | depends: T11
Goal: The project page shows English commands, names and outputs.
- [ ] E08-T09-C1: `index.html` and `page.js` on `gh-pages` show the new commands, names and outputs, and not one old name.
- [ ] E08-T09-C2 [manual]: The developer has looked at the page and it reads well.
Out of scope: The Turkish text of the page, where only the names change; a new design.
Documents: `gh-pages` (`index.html`, `page.js`)

## T12 leftovers-and-language-notes
status: completed | issue: github#50 | branch: feature/E08-T12-leftovers-and-language-notes | pr: #51 (f1e9152) | depends: T11
Goal: The end-to-end test answers the approval in English, and the decisions about the new grammar are in the repository.
- [ ] E08-T12-C1 [epic]: The test of the installed package approves with `y`, the only answer the program takes, and the draft is written.
Out of scope: Any change of the language, its spec or its code.
Documents: `docs/SESSIONS.md`, `docs/MEMORY.md` (decisions of 2027-01-01, marked as not implemented)

## T13 findings-of-the-epic-review
status: completed | issue: github#52 | branch: feature/E08-T13-findings-of-the-epic-review | pr: #53 (2e2e8e3) | depends: T12
Goal: What the review and the verification of the epic found is corrected.
- [x] E08-T13-C1: `docs/language/errors.md` and section 15 of `docs/language/spec.md` quote the messages as the program prints them; a test fails when one of the old Turkish messages is in them.
- [x] E08-T13-C2: A folder that holds nothing but `__pycache__` does not count as a file or directory of the repository in the tests of the names; a folder with any other file still does.
- [x] E08-T13-C3: `uv.lock` is not in the repository, and `.gitignore` names it, so that `uv run` does not bring it back.
- [x] E08-T13-C4: The six messages that still hold Turkish words without a Turkish letter are English: K503 (sending stops), K308 (a column listed twice), K110 (a date that does not exist), K104 (a word that cannot stand here) and the two usage lines of `Choose` and `Native`; a test fails when such a word is in a text of `kostur/` or `libs/`.
Out of scope: Any change of the language, or of any other message.
Documents: `docs/language/errors.md`, `docs/language/spec.md` (section 15, the quoted format only)
