import re

from .. import ast
from ..errors import Fault
from ..schema import TEXT
from ..table import Row, Table
from ..text import parse_every, parse_file, parse_name, parse_table, usage_fault
from .base import Verb


def table_schema(source, ctx):
    if source.kind == "file":
        return ctx.source_schema(source.files)
    if source.name not in ctx.names:
        raise Fault("K302", f"The name '{source.name}' was not given; write 'Call it {source.name}' first.")
    return ctx.names[source.name]


def table_of(source, ctx):
    return ctx.source_table(source.files) if source.kind == "file" else ctx.names[source.name]


class Open(Verb):
    name, node = "Open", ast.Open
    usage = ("Open <file>, ... [, file name as <new-column>], Open every .<extension> in <folder> [, file name as <new-column>], "
             "or Open <given-name>")

    def parse(self, src, line):
        parts, into = src.split(","), None
        if found := re.match(r"file name(?: as\b|$)", parts[-1].mask):
            into = parts.pop()[found.end():].strip()
            if not parts or not into:
                raise usage_fault(self.usage)
            into = parse_name(into)
        if every := parse_every(parts[0]):
            if len(parts) > 1:
                raise usage_fault(self.usage)
            return ast.Open(ast.TableRef("file", str(every), every=every), into, line=line)
        if into is None and len(parts) == 1:
            return ast.Open(parse_table(src), line=line)
        files = tuple(parse_file(part) for part in parts)
        return ast.Open(ast.TableRef("file", ", ".join(files), files), into, line=line)

    def check(self, step, schema, ctx):
        if step.source.every:
            count = len(step.source.files)
            ctx.add("B13", f"{step.source.name}: {count} file{'s' if count > 1 else ''} opened: {', '.join(step.source.files)}")
        opened = table_schema(step.source, ctx)
        if step.into is None:
            return opened
        opened.must_be_new(step.into)
        names = {}
        for file in step.source.files:
            names.setdefault(_stem(file), []).append(file)
        for name, files in names.items():
            if len(files) > 1:
                ctx.add("B12", f"'{step.into}' is '{name}' for the rows of {' and '.join(files)}; they cannot be told apart.")
        return opened.adding(step.into, TEXT)

    def run(self, step, table, ctx):
        opened = table_of(step.source, ctx)
        if step.into is None:
            return opened
        return Table(opened.columns + (step.into,), tuple(
            Row({**row.values, step.into: _stem(file)}, row.origin) for row in opened.rows for file, _ in row.origin))

    def explain(self, step, today):
        if step.source.kind != "file":
            return f"Back to the table '{step.source.name}'."
        several = len(step.source.files) > 1
        text = f"{', '.join(step.source.files)} {'are opened as one table, one below the other' if several else 'is opened'}."
        if step.source.every:
            text = f"{step.source.name}, by name: {text}"
        return text + (f" '{step.into}' is the name of the file without its extension." if step.into else "")


def _stem(file):
    """The name of a file without its folder and its extension."""
    return file.rsplit("/", 1)[-1].rsplit(".", 1)[0]
