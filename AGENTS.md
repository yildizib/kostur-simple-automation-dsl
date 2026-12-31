# Agent guide

<!-- devflow:start (written by devflow; the project part goes outside this block) -->
## devflow

This project is built with devflow, which checks every step.

- One agent: no sub-agents, no parallel agents.
- No commit or push to `main`, `develop` or `gh-pages`.
- Never claim a check passed without running it. Never write a proof by hand.
- No secrets in code, documents or messages.
- When a right is missing, ask the developer.
- Never edit the files of devflow by hand: `.devflow/version` and this part.

Commands: `devflow status` shows where the project stands, `devflow setup check` what is missing.

- Plan: `docs/plan/`
- Where the work stopped: `docs/session.md`, when it exists
- The command of every check: `.devflow/config.yml`
<!-- devflow:end -->

## Project

Koştur is a readable automation language: AI writes the task, a person who does not program reads and approves it. Python 3.11+.

- Core in `kostur/`, standard libraries in `libs/` (package `kostur_libs`), samples in `samples/`, tests in `tests/`.
- Order of work: decision, then documents, then code. `docs/dil/spec.md` is binding, `docs/dil/spec_tr.md` is its translation; change both together.
- Decisions with their reasons: `docs/MEMORY.md` and `docs/architecture/adr/`. Code style: `docs/coding-standards.md`.
- Talk to the developer in Turkish. Everything written is English: documents, plans, commit messages, issues, pull requests; the only exception is the Turkish part of `README.md`. Messages and samples follow in E08.
- Tests: `.venv/bin/pytest`; devflow runs `.venv/bin/python checks/run_tests.py`, which writes one `passed`, `failed` or `skipped` line per test. A test never sends e-mail.
- The scripts behind the checks of `.devflow/config.yml` are in `checks/`; `sh checks/setup.sh` prepares `.venv`.
- Steps that `devflow rights show` names as granted need no question: commit, push, the pull request of a task, the next task of an approved epic. Ask before the plan and the acceptance of an epic, a release, a changed check command, and a decision about the language that no document answers.
- A plan names for every criterion of an epic, such as E02-C1, the task whose test carries its ID; show this to the developer with the plan.
- Merge a task only when the CI of its last commit is green: push the branch, which starts the CI, wait for it with `gh run watch <id> --exit-status`, then `devflow task finish`.
