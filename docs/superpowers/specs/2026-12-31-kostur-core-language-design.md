# Koştur: design of the interpreter

Date: 2026-12-31 · Rules of the language: [docs/language/spec.md](../../language/spec.md) (binding). This document only tells how the interpreter is built.

## Purpose

An automation language that AI writes and that someone who does not program reads and approves. Parts are reused as libraries.

## Goals

- All spelling, column, type and permission errors are shown together, with line numbers, before any step runs.
- New work (a file type, a sending, a calculation) is added without changing the core, with a `.lib` file and, if needed, a driver.
- The person can find out with `debug` where a row was dropped.
- The work of `tahsilat.task` gives the same result in the new notation (spec 17.4).

**Not a goal (0.1):** real e-mail, a scheduler, `AI read`, downloading libraries, a browser version.

**Must not happen:** the user having to learn variables, loops or functions; silent data loss or silent assumptions.

## Approaches

| Approach | Advantage | Disadvantage |
|---|---|---|
| **Small core + libraries written in the language + Python drivers (chosen)** | the core stays fixed, words come with an import | needs two file types and a loader |
| Everything in the core, one Python file per verb | the least code | all new work needs Python, no reuse within the language |
| A general-purpose language | everything can be written | the goal "everyone understands it by reading" gets weaker |

## Structure

```
.task ─▶ parser ─▶ AST ─▶ loader ─▶ check ─▶ engine ─▶ effects
                           ▲  .lib     │        │
                           └─ drivers  └─ acikla └─ dene, debug
```

```
kostur/              core
  ast.py, program.py   nodes as parsed, and as bound to the libraries (spec 5, 16.5)
  errors.py            Diagnostic, Fault, Report (spec 15)
  values.py            types, constants, cells, display, Format (spec 3.4, 6, 7.3)
  text.py, lines.py    lines, closed regions, reading names and texts (spec 1-3)
  expr.py, evaluate.py conditions, calculation, templates: parse, check and compute (spec 8, 9)
  parser.py, steps.py, library_parser.py   .task and .lib → AST
  verbs/               every core verb is one file: parse, check, run, explain (spec 11)
  calls.py             library steps: Calculate and Send (spec 13, 16.6)
  table.py, schema.py, sources.py   tables, column types, data files (spec 7, 10.3)
  library.py, bind.py  Import, visibility, matching drivers, expanding bodies (spec 16)
  check.py             permission rules and the walk through the schema (spec 10)
  engine.py            computing; touches nothing outside (spec 12.1)
  effects.py, runner.py, history.py   effect queue, approval and applying, history (spec 12, 13.3)
  compiler.py          joins the whole line: compile_task, compute_task, check_library
  drivers.py, env.py   driver contract; files, clock and terminal (real and in memory)
  explain.py, trace.py, cli.py   commands
libs/                standard libraries (Python package `kostur_libs`): <name>/<name>.lib and driver.py
samples/             sample tasks sorted into categories, with their data
tests/
```

The dependency has one direction: `kostur_libs` uses the core, the core does not know the package `kostur_libs`. A test checks this.
`openpyxl` is only in `kostur_libs`.

## Technology

Python 3.11+, `.venv` in the project, `openpyxl`, `pytest` for development. The parser is written by hand. The code is English, the user messages are Turkish.

## Phases

1. Core: text, values, parser and AST
2. Core: table verbs and checking, with tables in memory
3. `Import`, `Step`, `File`, `Native`
4. The libraries `csv` and `excel`
5. `email`, `dene` and `calistir`, approval and history
6. `regex`, `maskeleme`, `debug`, `acikla`, an end-to-end example

Every phase ends with the tests of the related tables of spec 17.

## Left to the implementer

The details of the AST classes, the look of the table output, the names of internal functions.
