from .. import ast
from ..effects import SaveEffect
from ..text import after, parse_file
from .base import Verb


class Save(Verb):
    """Which files may be written is a permission rule, see check.py."""
    name, usage, node = "Save", "Save as <file>", ast.Save

    def parse(self, src, line):
        return ast.Save(parse_file(after(src, "as", self.usage)), line=line)

    def check(self, step, schema, ctx):
        return schema

    def run(self, step, table, ctx):
        ctx.effects.append(SaveEffect(step.file, table, ctx.place(step.line), ctx.old_file(step.file)))
        return table

    def explain(self, step, today):
        return f"The table is saved to the file {step.file}."
