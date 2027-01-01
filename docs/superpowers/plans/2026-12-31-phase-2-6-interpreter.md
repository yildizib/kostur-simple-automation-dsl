# Koştur Phases 2-6: Interpreter, Standard Libraries, Samples Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Check, dry-run, debug and run `.task` files, with every file type and send step coming from `.lib` files, plus a categorised `samples/` folder.

**Architecture:** parse → load libraries → bind (expand `Step` bodies, attach drivers) → check (schema walk) → engine (compute) → effects.
Each core verb is one module with its pattern, check, run and Turkish explanation. The host passes in environment, drivers and standard libraries.

**Tech Stack:** Python 3.11+, pytest; `openpyxl` only in `kostur_libs`.

**Spec:** [docs/language/spec.md](../../language/spec.md) · [design](../specs/2026-12-31-kostur-core-language-design.md)

## Global Constraints

Those of [phase 1](2026-12-31-phase-1-parser.md), and: `kostur` never imports `kostur_libs`; `dene` and `debug` change no file.

## Review Focus

- A formula-like text (`=1+1`) saved to a spreadsheet stays text.
- The same customer twice in one run with `once per`: stop, send nothing.
- Division by zero after a `Save`: no file written.
- A corrupt history file: stop, do not send again.
- A driver that raises: a Turkish diagnostic with the row, no traceback.

### Task 1: Modular core
**Files:** split `kostur/parser.py` into `lines.py`, `steps.py`, `parser.py`, `library_parser.py`; create `kostur/verbs/<verb>.py`
- [x] Phase 1 tests stay green after the split

### Task 2: Tables, evaluation, verbs, check
**Files:** `kostur/table.py`, `evaluate.py`, `schema.py`, `check.py`; tests `test_table.py`, `test_check.py`
- [x] Tests with in-memory drivers: spec 7.2, 7.3, 8, 9, 10.2, 10.3, 11

### Task 3: Libraries and drivers
**Files:** `kostur/library.py`, `bind.py`, `program.py`, `drivers.py`, `env.py`; test `test_library.py`
- [x] Tests: every row of spec 17.5

### Task 4: Engine, effects, history
**Files:** `kostur/engine.py`, `effects.py`; test `test_engine.py`
- [x] Tests: spec 12, 13 and every row of 17.4

### Task 5: Standard libraries
**Files:** `libs/<name>/<name>.lib`, `libs/<name>/driver.py`; test `test_std.py`
- [x] Tests: listings in spec 18 equal the shipped files; round trips; faults K404, K407, K408, K507

### Task 6: Commands
**Files:** `kostur/cli.py`, `explain` in each verb; test `test_cli.py`
- [x] Tests: seven commands, exit codes 0/1/2, no traceback

### Task 7: Samples
**Files:** `samples/<category>/`, `samples/README.md`; test `test_samples.py`
- [x] Categories: `temel`, `rapor`, `eposta`, `kutuphane`, `gizlilik`, `bolge`; each with its own data, and `lib/` where needed
- [x] Test: every sample passes `kontrol` and `dene` without errors and leaves its folder unchanged

### Task 8: One folder per library
**Files:** `libs/<name>/{<name>.lib,driver.py}` (Python package `kostur_libs`), `libs/README.md`, `pyproject.toml`
- [x] The core does not mention `kostur_libs`; a clean non-editable install finds every library

### Task 9: csv separator
**Files:** spec 18.1 (both languages), `libs/csv/driver.py`, `Target.decimal` in `kostur/drivers.py`; test `test_std.py`
- [x] Reading finds `;`, tab or `,`; decimal commas never split a cell of a `;` file
- [x] Writing follows the `Format`; a written file reads back the same

### Task 10: Real e-mail (`smtp`)
**Files:** spec 12.2, 12.3, 13.3, 16.6, 18.7 (both languages), `libs/smtp/`, `kostur/{drivers,effects,history,runner}.py`, `samples/email/real-sending.task`; tests `test_smtp.py`, `smtp_server.py`
- [x] `prepare` runs before the first question; a failure applies nothing
- [x] A refused recipient is B04, skipped and not recorded; a lost connection stops with K503
- [x] Drafts never count as sent; the password is never in a file or a message
- [ ] One message through a real server (needs the user's account)

### Task 11: Samples as a regression suite
**Files:** `tests/test_samples.py`, `tests/expected/<category>/<sample>.txt`, `samples/basics/stock-value.task`
- [x] Every sample: `kontrol`, `acikla`, `dene`, `calistir`; output and written files equal the expected result (date fixed to 2026-12-31)
- [x] Every core verb and standard library occurs in a sample; no expected file without a sample
- [x] Files left by a run by hand, and a real `eposta.toml`, do not reach the test
- Rule: a spec change that alters a result updates `tests/expected/` in the same change, and the diff is read
