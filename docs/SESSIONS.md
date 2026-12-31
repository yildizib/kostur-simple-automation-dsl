# Session notes

The newest session is on top. The decisions in force are listed in [MEMORY.md](MEMORY.md).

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
