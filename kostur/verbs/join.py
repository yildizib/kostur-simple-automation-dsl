from .. import ast
from ..errors import Fault
from ..schema import TEXT
from ..text import cut_at_by, parse_columns, parse_name
from ..values import render
from .base import Verb, check_columns
from .groups import grouped


class Join(Verb):
    name, usage, node = "Join", "Join <column> by <column>, ...", ast.Join

    def parse(self, src, line):
        column, groups = cut_at_by(src, self.usage)
        return ast.Join(parse_name(column), tuple(parse_columns(groups)), line=line)

    def check(self, step, schema, ctx):
        schema.type(step.column)
        check_columns(step.groups, schema, " in 'by'")
        if step.column in step.groups:
            raise Fault("K308", f"'{step.column}' is both joined and grouped.")
        return schema.only(step.groups).adding(step.column, TEXT)

    def run(self, step, table, ctx):
        def lines(members):
            shown = [render(m.values[step.column], ctx.fmt) for m in members if m.values[step.column] is not None]
            return "\n".join(shown) if shown else None
        return grouped(table, step.groups, {step.column: lines})

    def explain(self, step, today):
        return (f"For each {', '.join(step.groups)}, the values of '{step.column}' are joined into one text, "
                f"one per line; only these columns remain.")
