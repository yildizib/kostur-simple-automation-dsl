# Project memory

The decisions in force and their reasons. When a decision changes, its line is updated; the old one stays in [SESSIONS.md](SESSIONS.md).
The rules of the language are not repeated here, they are in [language/spec.md](language/spec.md).

## Way of working

- Order: first the decision, then the documents, then the code.
- `spec.md` is binding and has no translation.
- We talk in Turkish. Documents, plans, commit messages, issues and pull requests are in English; the only exception is the Turkish part of `README.md`.
- Grammar, AST, type names, syntax patterns and code identifiers are English everywhere. The compiler uses the names of `spec.md` exactly.
- Session notes go into `SESSIONS.md`, decisions into this file.
- The words of the language are English. The messages for the user and the names of the commands are still Turkish (without Turkish letters in the commands); epic E08 makes them English.

## Decisions

| Decision | Reason |
|---|---|
| The language is called Koştur | `tarif` was not the name the user wanted |
| Not a general-purpose language but an automation language: AI writes, someone who does not program reads and approves | with variables, loops and functions it would no longer be readable |
| An interpreter in Python 3.11+, `.venv`, a parser written by hand | the language is still changing; clear errors, in Turkish too, are easy to give |
| No Excel, CSV or e-mail in the core; all of them are libraries. The file types of the tool (`.xlsx`, `.csv`) are recognised from the extension and need no `Import`; libraries that bring steps, and the regional format, are still imported (decided 2027-01-01, not implemented yet) | the core stays small, new work is added without touching it; `Import excel` tells the reader nothing that the file name does not |
| A library has two kinds of definition: `Step` and `File` | the earlier model `Type/Effect/Format/Recipe` was more complicated than needed |
| A library step is called by its own word, there is no `Apply` | an imported `Email` should be recognised directly |
| The lowest level is bound with `Native` to an installed Python driver; there is no Python code in a `.lib` | a library file can still be checked by reading it |
| A new need goes through three steps: (1) write it in Koştur as a `Step` with a `Do` body; (2) if the language cannot express it, ask whether a small, general verb is missing and add that verb; (3) only then bind it to a Python driver with `Native`. A verb enters the language only if it serves at least three different kinds of office work; work with the outside world, such as reading a PDF, goes straight to step 3 | the developer's rule for the design of the language and its grammar, set on 2027-01-01: the language should not swell, and what a task does should stay readable |
| Permission, approval, `once per` and history are in the core; a library cannot give permission | who approves the task sees all effects in the task itself |
| The user and AI write the libraries, the everyday user only imports them | the documents were split in two accordingly |
| Plain Python first; the core reaches files, network, clock and terminal only through the environment object | so that it can run on WebAssembly later |
| Masking (`Mask`) and regex are libraries of their own; masking does not rely on a pattern | data should not stay visible when a pattern does not match |
| The regional format (`Format`) comes from a library: `Import tr`, `Import en-us`; `tr` when none is written | numbers and dates in the data are written differently by region; the constants in a task do not change, so that a task means the same everywhere |
| The core verb `Only` was added | the original column should not stay in the file after masking |
| Every core verb is one file (`kostur/verbs/`): parse, check, run and explain together | a new verb is one file and one line; no other module changes |
| Drivers and standard libraries are found through the entry points of Python packages | the core does not know the package `kostur_libs` at all, other packages are added the same way |
| Standard libraries are in `libs/<name>/`, the `.lib` file next to its driver; only those that belong to one task are in the folder `lib/` next to the task | everything of a library is in one place; easy to add and to remove |
| The csv separator is found from the file when reading; when writing it is `;` if the decimal sign is a comma, `,` if it is a point | Excel does the same by region; the task does not deal with separators |
| Samples that run are in `samples/<category>/`, each with its own data; the tests run all of them | samples should not break silently when the language changes |
| The expected results of the samples are in `tests/expected/`; renewing them needs a separate command (`KOSTUR_UPDATE=1`) | when the language or the spec changes, a silent change of a result should show in a test |
| `Draft email` writes drafts and needs no approval, `Send email` really sends. Replaces `Import email` and `Import smtp` (decided 2027-01-01) | real sending should be in plain sight of who reads the task, in the step itself; a person who does not program does not know the word `smtp` |
| Server and sender are in the file `email.toml`, the password only in the Keychain or in an environment variable | the password should not get into tasks, library files or git |
| Only real sending has a history; `Draft email` keeps none (decided 2027-01-01) | a draft is a rehearsal and must show the same result every time; a person whose draft was written must not count as sent |
| `Send` always says how often: `once per <column>`, with or without `every <n> days`, or `every time`. Keys and addresses are compared like `is`, without capital letters | who reads the task sees whether somebody can get the message again; `a@x.com` and `A@X.com` are one person |
| A row that a `Send` leaves out because it was sent before stays in the table of the next step; rows with a missing value or a wrong address do not (decided 2027-01-02) | after an interruption between two `Send` steps the second e-mail would be missing without a word; the price is that a `Save` after a `Send` is not a list of today's e-mails |
| `if empty` stands at the sending step and holds for every value used in the fields and in `once per`; without it the task stops. Replaces the section `Problem` (decided 2027-01-01) | who reads the e-mail sees at the same place what happens to a row with a missing value; a greeting without a name must not go out unseen |
| One approval screen for `run` and `approve`: what will happen, the warnings, the conditions, the most unusual record, the question. Notices without a risk, such as "sent before", are not warnings | whoever decides sees the risks first; a warning that comes every week is no longer read |
| The driver prepares (`prepare`) before the first question | no half-done work when a setting is missing |
| A scheduled run only prepares (`prepare`); approval is given later with `approve`. It sends by itself only if the task says so with `Send without asking`, within the limit written there and only to addresses approved before for the same version of the task ([ADR 0005](architecture/adr/0005-send-without-asking.md), decided 2027-01-01) | no e-mail should go out by accident while nobody is there, but a daily report to the own team should not need an approval every day |
| What is approved is the content stored while preparing; if the task or a `lib/` file changed, the approval is refused (K510) | nobody should approve anything other than what they saw |
| A new preparation stands beside what still waits. `once per` replaces by key, `every time` keeps both, of a file the newest version waits; older ones are asked about separately, and after a change of the task they can only be deleted, with a yes (decided 2027-01-01) | who was away for two weeks must not lose the customers of the first week without knowing it |
| A record is noted in the history as unclear before it is handed over; the note goes when the sending is known to have worked or to have been refused. The pending file is written again after every record, before the note goes | at whatever point a sending is interrupted, the same e-mail should not go out twice without a question that says it may have arrived |
| `every <n> days` counts from the day planned in `When` (decided 2026-12-31) | a computer that slept on Monday and prepared on Tuesday skipped the next Monday |
| A changed task name, `once per` column or `to` starts a new history and gives the warning U05; the old history is not taken over | taking it over could leave out people silently; the person decides whether to write the old name again |
| `When` has four patterns, the day of the month is at most 28 | a person should understand it by reading; some months should not be skipped silently |
| Every system uses its own scheduler: `launchd` on macOS, `systemd` on Linux; one module each behind a shared interface. No `cron` and no process that is always on | `cron` does not make up for what was missed during sleep, nothing runs once an always-on process is closed; no extra program is installed |
| Windows was left for later | it needs separate code for notifications and locking, and a Windows computer to try it on; it is added to the interface as a single module |
| GitHub CI runs all tests only on Linux, with the oldest and the newest Python; if all pass, the package is built and tried in a clean environment. It does not publish to PyPI | a broken version should not be packaged; publishing cannot be undone and needs a separate decision |
| The install script installs only into the folder of the user (`~/.local`) and does not change a `kostur` file of someone else | no administrator rights needed, and removing it means deleting two paths |
| The project page is on the separate branch `gh-pages` without source code and uses no outside service | the code of the site should not mix with the language; no visitor data should go to a third party |
| A release goes out with a pull request `develop` → `main`; it is not merged before CI passes. The first release is 0.1.0 | `main` should always show a version that was tried |
| A release is published on GitHub Releases, not on PyPI | publishing on PyPI cannot be undone and needs a separate decision |
| The default branch on GitHub is `develop`, the published version is on `main` | daily work is on `develop`; the install addresses point to `main` |
| Everything written is English, except the Turkish part of `README.md`; messages, commands, names and samples follow in E08, before E03 | the developer decided it on 2027-01-01; E03 adds new messages and samples, which should be English from the start |
| E08 replaces the Turkish names (commands, settings, libraries, files) at once; the old names stop working | the developer decided it on 2027-01-01: no support for old names is needed; the release note tells users of 0.1.0 what to change |
| Rounding is written by who wants it, at the end of the calculation: `, rounded to 2` in `Add`. Nothing is rounded by itself (decided 2027-01-02) | a percent with 28 digits cannot be read in a file, but the total of an amount must not change silently |
| The notice of `Match` says how many rows found nothing and names three of them (decided 2027-01-02) | a list of 346 invoices hides the notice that matters |
| `last day of last month` and `last day of this month` are date values; no other form (decided 2027-01-02) | a month end must give the same delays on whatever day it runs |
| `once per <column> every month` (decided 2027-01-02, not built yet: E14) | with `every 20 days` a report sent late on 25 January keeps the one of 1 February from going out |
| The imported `Format` also holds for dates and yes/no written into Excel (decided 2027-01-02, not built yet: E14) | with `Import en-us` the file was still Turkish |
| The share of the whole table, bringing spellings of a name together, and `by` or `in` inside a name are not in 0.2.0 (decided 2027-01-02) | none of them stops a task from being written; they stay in SESSIONS.md |
