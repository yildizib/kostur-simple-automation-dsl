# 0003 The e-mail attachment is an optional field

Status: accepted
Date: 2026-12-31

## Context

The step `Email` needs an attachment. Today all fields of a library are required; tasks that are valid in 0.1 must keep working exactly as they are.

## Decision

In the `.lib` language, a field can be written as `optional`. The step `Email` gets the field `attach  document optional`; one document is attached to an e-mail.

- `Import smtp` sends the document as a real attachment.
- `Import email` does not send: it writes the draft to the file `outbox.csv` and the document to the folder `giden/`; the person can open it and look.
- The approval question also tells the number of attachments. The sending history and `once per` do not change.

## Alternatives

- A second step such as `EmailWithFile`: two words and two permission lines for the same job.
- Making the field required: breaks all existing tasks.

## Consequences

`spec.md` 16.4 and 16.8 change. The behaviour and the history of tasks without an attachment stay the same.

## Note of 2027-01-01

Since 0.2.0 `Send email` and `Draft email` stand for `Import smtp` and `Import email`, and there is no `outbox.csv`. Where a draft keeps its document is decided with the plan of E04.
