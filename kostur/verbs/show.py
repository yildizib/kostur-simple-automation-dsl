from .. import ast
from ..text import usage_fault
from .base import Verb


class Show(Verb):
    name, usage, node, needs_rest = "Show", "Show", ast.Show, False

    def parse(self, src, line):
        if src:
            raise usage_fault(self.usage)
        return ast.Show(line=line)

    def check(self, step, schema, ctx):
        return schema

    def run(self, step, table, ctx):
        ctx.show(table)
        return table

    def explain(self, step, today):
        return "The table is shown on the screen."
