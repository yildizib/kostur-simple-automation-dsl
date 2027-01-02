from .. import ast
from ..errors import Fault, SyntaxFault
from ..schema import EMPTY, NUMBER, TEXT, TYPE_NAMES, UNKNOWN, Schema
from ..table import Row, Table, group_key
from ..text import after, cut_at_by, parse_every, parse_name, parse_table
from ..values import canonical, kind_of
from .base import Verb
from .open import table_of, table_schema


NAMED = 3  # a longer list hides the other notices


def _named(missing):
    """Each value once; of many only the first ones and the number of the others."""
    values = list(dict.fromkeys(missing))
    more = len(values) - NAMED
    return ", ".join(values[:NAMED]) + (f" and {more} more" if more > 0 else "")


class Match(Verb):
    name, usage, node = "Match", "Match with <file | given-name> by <column>", ast.Match

    def parse(self, src, line):
        table, key = cut_at_by(after(src, "with", self.usage), self.usage)
        if len(table.split(",")) > 1 or parse_every(table):
            raise SyntaxFault("K203", "Match takes one table. Open the files together in a step before, name the result with Call it, "
                              "and write that name here.")
        return ast.Match(parse_table(table), parse_name(key), line=line)

    def check(self, step, schema, ctx):
        other = table_schema(step.source, ctx)
        left, right = schema.unmixed(step.key), self._other_key(step, other)
        if left != right and not {left, right} & {EMPTY, UNKNOWN} and {left, right} != {NUMBER, TEXT}:
            raise Fault("K303", f"'{step.key}' is {TYPE_NAMES[left]} in one table and {TYPE_NAMES[right]} in the other.")
        shared = [c for c in other.types if c in schema and c != step.key]
        if shared:
            ctx.add("B03", f"These are in both tables; the ones from {step.source.name} were not taken: {', '.join(shared)}.")
        new = {c: t for c, t in other.types.items() if c not in schema}
        return Schema({**schema.types, **new}, schema.known and other.known, {**other.examples, **schema.examples})

    @staticmethod
    def _other_key(step, other):
        try:
            return other.unmixed(step.key)
        except Fault as fault:
            raise Fault(fault.code, f"{step.source.name}: {fault.message}") from None

    def run(self, step, table, ctx):
        other, key = table_of(step.source, ctx), step.key
        kinds = {kind_of(r.values[key]) for t in (table, other) for r in t.rows if r.values[key] is not None}
        as_key = group_key if len(kinds) < 2 else lambda value: canonical(value, ctx.fmt)
        found = {}
        for row in other.rows:
            if (value := row.values[key]) is None:
                continue
            if as_key(value) in found:
                raise Fault("K502", f"The value {canonical(value, ctx.fmt)} of '{key}' is in more than one row: "
                                    f"{found[as_key(value)].place()}, {row.place()}.")
            found[as_key(value)] = row
        new = [c for c in other.columns if c not in table.columns]
        rows, missing = [], []
        for row in table.rows:
            value = row.values[key]
            match = found.get(as_key(value)) if value is not None else None
            if match is None:
                missing.append(canonical(value, ctx.fmt) or f"empty ({row.place()})")
            rows.append(Row({**row.values, **{c: match.values[c] if match else None for c in new}}, row.origin))
        if missing:
            of = f"{len(missing)} of {len(rows)} row{'s' if len(rows) > 1 else ''}"
            ctx.add("B02", f"No match in {step.source.name} for {of}: {_named(missing)}")
        return Table(table.columns + tuple(new), tuple(rows))

    def explain(self, step, today):
        return f"The information of the row with the same '{step.key}' is added from {step.source.name}."
