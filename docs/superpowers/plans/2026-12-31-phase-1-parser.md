# Koştur Phase 1: Values, Parser, AST Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Turn `.task` and `.lib` text into the AST of spec section 5, reporting every syntax error at once.

**Architecture:** Pure functions, no I/O. A line becomes a `Src` (text plus a mask in which quoted and bracketed regions are blanked), so
keyword searches never look inside opaque regions. Parsing continues after a bad line.

**Tech Stack:** Python 3.11+, pytest. No runtime dependency in this phase.

**Spec:** [docs/language/spec.md](../../language/spec.md) sections 1-6, 7.3, 9.2, 15, 16.1, 16.4, 17.1-17.3 · [design](../specs/2026-12-31-kostur-core-language-design.md)

## Global Constraints

- Identifiers follow the English names of spec.md; user messages are Turkish.
- The `kostur` package does no file, network, clock or terminal access outside `env.py` and `cli.py`; no threads or subprocesses.
- The `kostur` package never mentions `xlsx`, `csv` or `email`.
- Numbers are `Decimal`, 28 significant digits, half even.
- No commit unless the user asks.

## Review Focus

- `Keep a is x and b is y`: K112, never a silent text comparison (Task 2).
- CRLF, BOM and decomposed `ö`: same AST as the clean file (Task 3).
- Old one-line form `Email x to y`: K203 kept on the node, K201 wins if the word is undefined (Task 3).
- A regex with `\d{3}` in a field: stays raw, no K108 (Task 3).
- Very deep parentheses: K203, no crash (Task 2).

### Task 1: Values and diagnostics

**Files:** `pyproject.toml`, `kostur/__init__.py`, `kostur/errors.py`, `kostur/values.py`, `tests/test_values.py`

**Produces:** `Diagnostic(line, code, message, file)`, `SyntaxFault(code, message)`, `Kind`, `RelativeDay(days)`, `kind_of(value)`,
`parse_literal(raw) -> value`, `read_text_cell(raw) -> value`, `fold(s)`, `render(value)`, `canonical(value)`

- [x] Tests: every row of spec 17.1 and 17.2, the rendering table of 6.4; run, see them fail
- [x] Implement; run `pytest tests/test_values.py`, all pass

### Task 2: Names, strings, conditions, expressions

**Files:** `kostur/ast.py`, `kostur/text.py`, `kostur/expr.py`, `tests/test_expr.py`

**Produces:** `Src`, `Name(str)` with `.bracketed`, `parse_name(src)`, `parse_file(src)`, `parse_table(src)`, `parse_columns(src)`,
`parse_template(raw)`, `parse_plain(raw)`, `parse_condition(src)`, `parse_expression(src)`

- [x] Tests: every row of spec 17.3, precedence and left association, K106-K112; run, see them fail
- [x] Implement; run `pytest tests/test_expr.py`, all pass

### Task 3: Task and library parser

**Files:** `kostur/parser.py`, `tests/test_parser.py`, `tests/test_docs.py`

**Produces:** `parse_task(data: bytes | str, file) -> (Task, [Diagnostic])`, `parse_library(data, file) -> (Library, [Diagnostic])`

- [x] Tests: weekly task gives 13 steps; three bad lines give three errors; section, `Choose` and library rules; run, see them fail
- [x] `tests/test_docs.py`: every `task` and `lib` block in `docs/` parses without errors
- [x] Implement; run `pytest`, all pass

Phases 2-6 are listed in the design document; each gets its own plan when it starts.
