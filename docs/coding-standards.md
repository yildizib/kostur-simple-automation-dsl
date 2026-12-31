# Coding standards

Status: draft from the existing code (2026-12-31)

Based on the existing code and the decision records 0001, 0002, 0003 and 0004.

| Topic | Rule | Seen in |
|---|---|---|
| Language | Python 3.11+; identifiers, comments and docstrings in English, messages to the user in Turkish with a diagnostic code | `kostur/verbs/total.py` |
| Layout | by hand, up to 140 characters in a line; the `format` check looks at the length, the blanks and the blank lines | `.devflow/config.yml` |
| Core verb | one module in `kostur/verbs/` with parse, check, run and explain, and one entry in `__init__.py` | `kostur/verbs/only.py` |
| Side effects | verbs compute only; files, network, clock and terminal go through the environment object, effects through the queue | `kostur/verbs/base.py`, `kostur/effects.py` |
| Errors | `Fault(code, message)`; whoever knows the line makes the `Diagnostic` | `kostur/errors.py` |
| Core and libraries | `kostur` never imports `kostur_libs`; drivers are found by entry point | `libs/__init__.py` |
| Library | `libs/<name>/<name>.lib`, with `driver.py` beside it if Python is needed | `libs/smtp/` |
| Tests | pytest functions named after the behaviour; tables in memory; nothing leaves the machine | `tests/test_verbs.py`, `tests/test_smtp.py` |
| Code checks | `ruff` finds mistakes and unused imports, it never formats; its rules are named in `pyproject.toml` | `pyproject.toml` |
| Coverage | the tests run at least 80 percent of the lines of the changed files in `kostur/`, `libs/` and `checks/`, taken together | `checks/run_coverage.py` |
| Dependencies | no runtime dependency with a known vulnerability; a tool for development goes into the `dev` extra | `.devflow/config.yml` |
| Samples | every core verb and library has a sample with its expected result in `tests/expected/` | `tests/test_samples.py` |
| Order of work | decision, then documents (`spec.md` binding, `spec_tr.md` its translation), then code | `docs/MEMORY.md` |
