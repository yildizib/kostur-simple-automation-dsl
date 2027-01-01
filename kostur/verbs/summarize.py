from .. import ast
from ..empty import notice_left_out
from ..errors import Fault, SyntaxFault
from ..schema import DATE, NUMBER, UNKNOWN
from ..text import after, parse_columns, parse_name
from .base import Verb
from .groups import (average_of, check_added, check_free, check_grouped, each, filled, grouped, needs_a_name, number_of_rows, total_of,
                     what_is_left)
from .pick import MEANT, check_compared


def _largest(values):
    return max(values, default=None)


def _smallest(values):
    return min(values, default=None)


_RESULTS = {"total": (NUMBER, total_of), "average": (NUMBER, average_of), "highest": (NUMBER, _largest), "lowest": (NUMBER, _smallest),
            "latest": (DATE, _largest), "earliest": (DATE, _smallest)}
_MEANT = {**MEANT, "sum": "total", "mean": "average", "max": "highest", "maximum": "highest", "min": "lowest", "minimum": "lowest"}
_WORDS = ", ".join(_RESULTS)
_EXAMPLE = "total <column> as <new-column>"


class Summarize(Verb):
    """Its lines are collected by the step reader, which builds the node."""
    name, usage, node, needs_rest = "Summarize", "Summarize by <column>, ...  or  Summarize", ast.Summarize, False

    def parse(self, src, line):
        return ast.Summarize(tuple(parse_columns(after(src, "by", self.usage))) if src else (), (), line=line)

    def check(self, step, schema, ctx):
        check_grouped(step.groups, None, schema)
        result, names = schema.only(step.groups), set()

        def kind(line):
            check_free(line.name, step.groups)
            if line.name in names:
                raise Fault("K308", f"The name '{line.name}' is given twice; every line needs a name of its own.")
            if line.what == "count":
                return NUMBER
            (check_added if line.what in ("total", "average") else check_compared)(line.what, line.column, step.groups, schema)
            return _RESULTS[line.what][0]
        for line in step.lines:
            ctx.line = line.line
            result = result.adding(line.name, ctx.attempt(lambda: kind(line), UNKNOWN))
            names.add(line.name)
        ctx.line = step.line
        return result

    def run(self, step, table, ctx):
        for line in step.lines:
            if line.column is not None:
                ctx.line = line.line
                notice_left_out(line.what, line, table.rows, ctx)
        ctx.line = step.line
        return grouped(table, step.groups, {
            line.name: number_of_rows if line.what == "count" else filled(line.column, _RESULTS[line.what][1]) for line in step.lines})

    def explain(self, step, today):
        return f"{each(step.groups)}: {', '.join(map(_sentence, step.lines))}; {what_is_left(step.groups)}."


def _sentence(line):
    if line.what == "count":
        return f"'{line.name}' is the number of rows"
    return f"'{line.name}' is the {line.what}{' of' if line.what in ('total', 'average') else ''} '{line.column}'"


def no_lines():
    return SyntaxFault("K203", f"Write one line for each result below Summarize, indented and in lowercase: {_EXAMPLE}")


def parse_summary(src, number):
    """One line below `Summarize`."""
    word, _, _ = src.mask.partition(" ")
    rest = src[len(word):].strip()
    if word != "count" and word not in _RESULTS:
        if word in _MEANT:
            raise SyntaxFault("K203", f"Write '{_MEANT[word]}' instead of '{word}': {_MEANT[word]} {rest.text}".rstrip())
        raise SyntaxFault("K203", f"A line of Summarize begins with {_WORDS} or count, not with '{word}': {_EXAMPLE}")
    found = rest.find("as")
    column, name = rest.cut(found) if found else (rest, None)
    if column.find("by") or name and name.find("by"):
        raise SyntaxFault("K203", "The columns after 'by' are written once, on the line of Summarize: Summarize by <column>, ...")
    if word == "count":
        if column:
            raise SyntaxFault("K203", f"'count' counts rows and takes no column: count as {name.text if name else 'count'}")
        column = None
    elif not column:
        raise SyntaxFault("K203", f"It is written like this: {word} <column> as <new-column>")
    else:
        column = parse_name(column)
    if not name:
        raise needs_a_name(word, column.written if column else "", "as", f"{word} {column}" if column else "count")
    return ast.Summary(word, column, parse_name(name), line=number)
