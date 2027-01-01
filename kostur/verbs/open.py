from .. import ast
from ..errors import Fault
from ..text import parse_table
from .base import Verb


def table_schema(source, ctx):
    if source.kind == "file":
        return ctx.source_schema(source.name)
    if source.name not in ctx.names:
        raise Fault("K302", f"The name '{source.name}' was not given; write 'Call it {source.name}' first.")
    return ctx.names[source.name]


def table_of(source, ctx):
    return ctx.source_table(source.name) if source.kind == "file" else ctx.names[source.name]


class Open(Verb):
    name, usage, node = "Open", "Open <file | given-name>", ast.Open

    def parse(self, src, line):
        return ast.Open(parse_table(src), line=line)

    def check(self, step, schema, ctx):
        return table_schema(step.source, ctx)

    def run(self, step, table, ctx):
        return table_of(step.source, ctx)

    def explain(self, step, today):
        return f"{step.source.name} is opened." if step.source.kind == "file" else f"Back to the table '{step.source.name}'."
