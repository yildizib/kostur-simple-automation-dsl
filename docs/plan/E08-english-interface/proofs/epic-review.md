# E08 english-interface: review of the epic

## Review

Recorded by `devflow epic review` on 2027-01-01. It is a second look, not proof.

Reviewed code: 1ff407c836c1d4683efafbad21d94bdaa411195a

- open: docs/language/errors.md and docs/language/spec.md section 15 still quote messages in Turkish that the program prints in English
- open: uv.lock came in with T11, lists no dependency and nothing uses it
- open: tests of E08-T05-C1, E08-T07-C3 and E08-C4 fail where only __pycache__ of a renamed folder is left
- open: six messages of the program still hold Turkish words without a Turkish letter: kostur/runner.py:124, kostur/values.py:106, kostur/verbs/base.py:35, kostur/library_parser.py:138 and 154, kostur/steps.py:120
