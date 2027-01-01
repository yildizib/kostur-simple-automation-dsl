# E08 english-interface: review of the epic

## Review

Recorded by `devflow epic review` on 2027-01-01. It is a second look, not proof.

Reviewed code: 10e860aa1106d719340b1c9bc9772898949c61e9

- fixed: docs/language/errors.md and docs/language/spec.md section 15 still quote messages in Turkish that the program prints in English
- fixed: uv.lock came in with T11, lists no dependency and nothing uses it
- fixed: tests of E08-T05-C1, E08-T07-C3 and E08-C4 fail where only __pycache__ of a renamed folder is left
- fixed: six messages of the program still hold Turkish words without a Turkish letter: kostur/runner.py:124, kostur/values.py:106, kostur/verbs/base.py:35, kostur/library_parser.py:138 and 154, kostur/steps.py:120
- fixed: correction to the finding on uv.lock: it was a valid lock file of 42 packages, written by uv run; no check, install script or CI used it
- debt: docs/skills/writing-kostur-tasks/SKILL.md names the column types metin and karışık, the program prints text and mixed, and its example mixes Turkish and English file names; it is rewritten with the language change
