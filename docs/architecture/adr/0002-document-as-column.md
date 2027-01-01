# 0002 A document is a column of the row

Status: accepted
Date: 2026-12-31

## Context

A Word document is produced for every row and attached to the e-mail of the same row. The gravest mistake is a document that goes to another customer.

## Decision

The step `Word` of the new library `word` fills in the template and puts the document, in memory, into a new column:

```
Word
  template  hatirlatma.docx
  name      "{Sipariş No}.docx"
  into      belge
```

- The value of the row is written in the places marked `{Column}` in the template. A column that does not exist is an error; an empty value is handled by the line `if empty` of the sending step.
- `template` is a file name or a column that holds a file name; this way the template is chosen with `Choose` by the type of the customer.
  Every template that is used must be written on the `Use` line; if it is not, the task stops before any effect begins.
- A document column can only be attached; it cannot be used in a condition, in a text or in `Save`.
- The driver contract gets a new job that takes all values of the row and the template. The existing drivers do not change.

## Alternatives

- Writing the documents to a folder first and attaching them to the e-mail by file name: through a name clash or an old file, the wrong customer could get it.
- `Save as "{Sipariş No}.docx"`: `Save` writes a table, it does not fill in a template; it would have two separate meanings.

## Consequences

Document and recipient cannot be mixed up, because they stay in the same row. `try` writes no file. A pending approval stores the document itself.
