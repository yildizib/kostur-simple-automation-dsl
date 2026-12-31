# 0001 Joining rows into one text: `Join`

Status: accepted
Date: 2026-12-31

## Context

To show the items of a customer in one document or message, rows must be joined into one text. Today there is no way to do this;
the attempt with a library stayed limited to 8 items per order.

## Decision

`Join <column> by <column>, ...` becomes a core verb and works like `Total`: the group columns and the joined column remain.
The values are written in row order, each on a new line. An empty cell is skipped. The result is text. The separator cannot be chosen.

## Alternatives

- A library step: a `calculate` driver sees a single row and cannot join rows.
- An option for the separator: no need has come up; it can be added later in a compatible way.

## Consequences

There is no limit to the number of items any more. If a total of the same table is wanted too, `Total` and `Join` are done separately and combined with `Match`.
