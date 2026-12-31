# 0004 Word files are handled with `python-docx`

Status: accepted
Date: 2026-12-31

## Context

Word can split a sentence into many parts in the file; `{Müşteri}` can be split too. It must be filled in without breaking the formatting.

## Decision

`python-docx` is used only by `libs/word`. The core does not know it.

## Alternatives

- Handling zip and XML with the standard library: brings no dependency, but the risk of breaking the namespaces of Word and the burden of maintenance stay with us.

## Consequences

The installation also brings `lxml`. The package and the trial in a clean environment must cover this.
