# E08 english-interface

Status: accepted (2027-01-01)

Issue: github#29

Goal: A person meets only English in Koştur: messages, commands, settings, library names and sample tasks.

Out of scope: The project page on `gh-pages`, which follows with the release that carries the new names; support for the old names; a choice of language for the messages; the keywords of the language, which are English already; the Turkish `Format` (library `tr`) and the reading of Turkish data; the Turkish part of `README.md` and of the project page, where only the names change.

## Epic criteria

- E08-C1: The program prints no Turkish: every message, question, explanation and help text in `kostur/` and `libs/` is English, and a test fails when a Turkish letter or a word of the old messages is found there.
- E08-C2: The commands are `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`; an old command such as `dene` is refused like any unknown command.
- E08-C3: The settings are `email.toml`, `outbox.csv` and `KOSTUR_SMTP_PASSWORD` with English keys; the old names are not read.
- E08-C4: Every file and directory of the repository has an English name, except the Turkish copy of the samples in `samples/tr/`, and no old name such as `docs/dil` or `samples/eposta` is left.
- E08-C5: The samples come in two complete sets. `samples/en/` is English in everything (task, file names, column names, data, messages, library `masking`); `samples/tr/` is Turkish in everything; the result of every sample of both sets is the one that is kept for it.
- E08-C6: The release note names every old name and its new name, and tells a user of 0.1.0 to schedule again, rename the settings and the imports.

## Decisions

- Proof of the epic criteria: the test of T08 carries E08-C1 to E08-C6.
- The names below are proposed by the agent and approved with this plan; the principle is the developer's (2027-01-01): English everywhere, no support for the old names.
- Commands: `kontrol` to `check`, `acikla` to `explain`, `dene` to `try`, `debug` stays, `calistir` to `run`, `hazirla` to `prepare`, `onayla` to `approve`, `sutunlar` to `columns`, `bekleyenler` to `pending`; options `--bildir` to `--notify`, `--izle` to `--watch`.
- Settings: `eposta.toml` to `email.toml` with the keys `server`, `port`, `security`, `user`, `sender` (were `sunucu`, `port`, `guvenlik`, `kullanici`, `gonderen`); `giden.csv` to `outbox.csv`; `KOSTUR_SMTP_SIFRE` to `KOSTUR_SMTP_PASSWORD`; the example file becomes `email.toml.example`.
- Libraries: `maskeleme` to `masking`. `tr` and `en-us` stay: they name a regional format, not a word. The library of E05 is named `turkish`.
- Directories: `docs/dil` to `docs/language`; `samples/` folders `temel`, `eposta`, `rapor`, `kutuphane`, `gizlilik`, `bolge`, `siparis` to `basics`, `email`, `report`, `library`, `privacy`, `region`, `orders`; the files inside and `tests/expected/` follow. Files of `docs/language/`: `fiiller` to `verbs`, `hatalar` to `errors`, `kutuphaneler` to `libraries`, `ornekler` to `examples`, `tanim` to `overview`.
- The sample data files get English column names too, because a task names its columns; the values (customers, cities) stay as they are.
- The error codes (K101 and the like) do not change; their texts do.
- Work is split by what a person meets: messages of the check phase, messages of the run, the commands, the settings and scheduling, the names of files and samples, the documents, the page, and one task that carries the epic criteria and the release note.
- A commit on the epic branch touches only `docs/plan/`; all renames are made on task branches, each with its tests, so `develop` is green after every task.
- The samples are two sets (developer, 2027-01-01): `samples/en/` holds the folders now in `samples/`, with English data values too; `samples/tr/` is a Turkish copy with Turkish file names (some with Turkish letters, some without, so that a problem shows), messages, column names and data. The Turkish copy is the only place where names and data may be Turkish. The `region` sample is the American format in `en` (`Import en-us`) and the Turkish format in `tr` (`Import tr`). Settings, commands and keywords stay English in both.
- What a task writes in its own text or in its data is the writer's; the program does not touch it. The words the program itself prints in `explain` (for example `then`) are English.
- The proofs and locked criteria of earlier epics stay as they are: they are a record.

## Change log

- 2027-01-01: T05, T07, T10: E08: T10 for the .kostur file names, T05 depends on T10, stronger T07-C3
- 2027-01-01: T11, T09, C4, C5: E08: two sets of samples, `samples/en/` and `samples/tr/`; T09 now depends on T11
- 2027-01-01: E08, T09, T11: E08 now has two sets of samples, samples/en and samples/tr: new task T11, criteria E08-C4 and E08-C5 changed, T09 depends on T11 (developer, 2027-01-01)
- 2027-01-01: T11: T11-C5 changed: samples/en use Import en-us so the program writes no Turkish yes/no word; the library tr is in a sample of samples/tr only (developer, 2027-01-01)
- 2027-01-01: T09, T12, C7: T09 is cancelled and E08-C7 removed: the page belongs to the published release 0.1.0, whose commands are still Turkish, and the new grammar would change it again; it is planned with the language change. New task T12 for the leftovers of T03 and the session notes (developer, 2027-01-01)
- 2027-01-01: E08, T09, T12: The page belongs to the published 0.1.0 and the new grammar would change it again; E08-C7 removed, T12 added for the leftovers
- 2027-01-01: T12: E08-T12-C1 is proven by the installed package test, which runs in the epic verify
- 2027-01-01: T13: T13 added for what the review and the verification of the epic found: old messages in two documents, leftover cache folders in the tests of the names, uv.lock removed
- 2027-01-01: T13: T13: criterion C4 added for six messages that still hold Turkish words, C3 also names uv.lock in .gitignore
