from .. import ast
from ..text import after, parse_name, usage_fault
from .base import Verb

_ALPHABET = {letter: index for index, letter in enumerate("abcçdefgğhıijklmnoöpqrsştuüvwxyz")}


def text_key(text):
    """Digits, then letters in the order of the Turkish alphabet; capitals make no difference."""
    def rank(letter):
        if letter in _ALPHABET:
            return 2, _ALPHABET[letter]
        return (1 if letter in "0123456789" else 0), ord(letter)
    return [rank(letter) for letter in text.replace("I", "ı").replace("İ", "i").lower()]


class Sort(Verb):
    name, usage, node = "Sort", "Sort by <column>[, highest first]", ast.Sort

    def parse(self, src, line):
        column, *order = after(src, "by", self.usage).split(",")
        if order and [o.text for o in order] != ["highest first"]:
            raise usage_fault(self.usage)
        return ast.Sort(parse_name(column), bool(order), line=line)

    def check(self, step, schema, ctx):
        schema.unmixed(step.column)
        return schema

    def run(self, step, table, ctx):
        filled = [r for r in table.rows if r.values[step.column] is not None]
        empty = [r for r in table.rows if r.values[step.column] is None]

        def key(row):
            value = row.values[step.column]
            return text_key(value) if isinstance(value, str) else value
        return table.with_rows(sorted(filled, key=key, reverse=step.descending) + empty)

    def explain(self, step, today):
        return f"Sorted by the column '{step.column}', {'largest first' if step.descending else 'smallest first'}."
