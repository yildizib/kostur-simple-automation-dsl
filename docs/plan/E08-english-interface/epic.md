# E08 english-interface

Status: accepted (2027-01-01)

Issue: github#29

Goal: A person meets only English in Koştur: messages, commands, settings, library names, sample tasks and the project page.

Out of scope: Support for the old names; a choice of language for the messages; the keywords of the language, which are English already; the Turkish `Format` (library `tr`) and the reading of Turkish data; the Turkish part of `README.md` and of the project page, where only the names change.

## Epic criteria

- E08-C1: The program prints no Turkish: every message, question, explanation and help text in `kostur/` and `libs/` is English, and a test fails when a Turkish letter or a word of the old messages is found there.
- E08-C2: The commands are `check`, `explain`, `try`, `debug`, `run`, `prepare`, `approve`, `columns` and `pending`; an old command such as `dene` is refused like any unknown command.
- E08-C3: The settings are `email.toml`, `outbox.csv` and `KOSTUR_SMTP_PASSWORD` with English keys; the old names are not read.
- E08-C4: Every file and directory of the repository has an English name, and no old name such as `docs/dil` or `samples/eposta` is left.
- E08-C5: Every sample task is English, including its column names and the library `masking`, and its result is still the one that is kept for it.
- E08-C6: The release note names every old name and its new name, and tells a user of 0.1.0 to schedule again, rename the settings and the imports.
- E08-C7 [manual]: The project page on `gh-pages` shows English commands, names and outputs, and a reader of the English part finds nothing Turkish.

## Decisions

- Proof of the epic criteria: the test of T08 carries E08-C1 to E08-C6; the page is looked at by the developer (E08-C7).
- The names below are proposed by the agent and approved with this plan; the principle is the developer's (2027-01-01): English everywhere, no support for the old names.
- Commands: `kontrol` to `check`, `acikla` to `explain`, `dene` to `try`, `debug` stays, `calistir` to `run`, `hazirla` to `prepare`, `onayla` to `approve`, `sutunlar` to `columns`, `bekleyenler` to `pending`; options `--bildir` to `--notify`, `--izle` to `--watch`.
- Settings: `eposta.toml` to `email.toml` with the keys `server`, `port`, `security`, `user`, `sender` (were `sunucu`, `port`, `guvenlik`, `kullanici`, `gonderen`); `giden.csv` to `outbox.csv`; `KOSTUR_SMTP_SIFRE` to `KOSTUR_SMTP_PASSWORD`; the example file becomes `email.toml.example`.
- Libraries: `maskeleme` to `masking`. `tr` and `en-us` stay: they name a regional format, not a word. The library of E05 is named `turkish`.
- Directories: `docs/dil` to `docs/language`; `samples/` folders `temel`, `eposta`, `rapor`, `kutuphane`, `gizlilik`, `bolge`, `siparis` to `basics`, `email`, `report`, `library`, `privacy`, `region`, `orders`; the files inside and `tests/expected/` follow. Files of `docs/language/`: `fiiller` to `verbs`, `hatalar` to `errors`, `kutuphaneler` to `libraries`, `ornekler` to `examples`, `tanim` to `overview`.
- The sample data files get English column names too, because a task names its columns; the values (customers, cities) stay as they are.
- The error codes (K101 and the like) do not change; their texts do.
- Work is split by what a person meets: messages of the check phase, messages of the run, the commands, the settings and scheduling, the names of files and samples, the documents, the page, and one task that carries the epic criteria and the release note.
- A commit on the epic branch touches only `docs/plan/`; all renames are made on task branches, each with its tests, so `develop` is green after every task.
- The proofs and locked criteria of earlier epics stay as they are: they are a record.

## Change log

- 2027-01-01: T05, T07, T10: E08: T10 for the .kostur file names, T05 depends on T10, stronger T07-C3
