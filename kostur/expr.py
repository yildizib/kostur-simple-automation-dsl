"""Strings, templates, conditions and expressions (spec 3.3, 4.1, 9)."""
import re

from .ast import BinOp, Comparison, Condition, Field, Literal, Template
from .errors import SyntaxFault
from .text import OPERATORS, Src, parse_name
from .values import looks_like_thousands, parse_literal

_ESCAPES = {'""': '"', r"\n": "\n", r"\\": "\\"}
_MAX_DEPTH = 100


def _pieces(raw):
    """Splits the inside of a string into escapes, brace items and single characters."""
    return re.findall(r'""|\\.?|\{\{|\}\}|\{\s*\[[^\]]*\]\s*\}|\{[^{}]*\}|.', raw, re.S)


def _unescape(piece):
    if piece in _ESCAPES:
        return _ESCAPES[piece]
    if piece.startswith("\\"):
        raise SyntaxFault("K108", f"'{piece}' cannot be used in a text; write \\\\ for a backslash.")
    return piece


def parse_plain(raw):
    return "".join(_unescape(p) for p in re.findall(r'""|\\.?|.', raw, re.S))


def parse_template(raw):
    parts = []
    for piece in _pieces(raw):
        if len(piece) > 1 and piece[0] == "{" and piece != "{{":
            inside = piece[1:-1].strip()
            if not inside:
                raise SyntaxFault("K108", "The {} in the text is empty; write a column name inside.")
            parts.append(Field(parse_name(Src.of(inside))))
            continue
        if piece in "{}":
            raise SyntaxFault("K108", f"The text has an unpaired '{piece}'; write '{piece * 2}' for the sign itself.")
        text = piece[0] if piece in ("{{", "}}") else _unescape(piece)
        if parts and isinstance(parts[-1], str):
            parts[-1] += text
        else:
            parts.append(text)
    return Template(tuple(parts))


def _literal(raw, notes):
    value = parse_literal(raw)
    if looks_like_thousands(raw):
        whole = raw.replace(".", "")
        notes.append(("U03", f"'{raw}' here means {raw.replace('.', ',')}; if you meant {whole}, write '{whole}'."))
    return Literal(value, raw)


# Conditions

def parse_condition(src):
    return Condition(tuple(_comparison(part) for part in _split_or(src)))


def _split_or(src):
    parts = []
    while m := src.find("or"):
        part, src = src.cut(m)
        parts.append(part)
    return parts + [src]


def _comparison(src):
    found = src.find(*OPERATORS)
    if not found:
        raise SyntaxFault("K203", "A condition is written like this: <column> is <literal>; "
                                  "instead of is you can use over, under, before, after, contains, is empty, is not empty.")
    left, rest = src.cut(found)
    operator = found[0]
    if not left:
        raise SyntaxFault("K203", f"A column name is missing before '{operator}'.")
    column = parse_name(left)
    if operator == "is":
        if rest.text in ("empty", "not empty"):
            return Comparison(column, f"is {rest.text}")
        if rest.text == "not" or rest.mask.startswith("not "):
            operator, rest = "is not", rest[4:].strip()
    return Comparison(column, operator, _value(rest, operator))


def _value(src, operator):
    if not src:
        raise SyntaxFault("K203", f"A value is missing after '{operator}'.")
    if (inside := src.quoted) is not None:
        text = parse_plain(inside)
        if not text.strip():
            raise SyntaxFault("K111", "It cannot be compared with an empty text; write 'is empty'.")
        return Literal(text.strip(), text, quoted=True)
    if '"' in src.text:
        raise SyntaxFault("K203", f"There is extra text next to the quoted value: {src.text}")
    literal = _literal(src.text, src.notes)
    if isinstance(literal.value, str):
        if src.find("and"):
            raise SyntaxFault("K112", "There is no 'and'; write the second condition on its own Keep line. "
                                      f'If it is part of the value, use quotes: "{src.text}"')
        if "," in src.text or src.find(*OPERATORS):
            raise SyntaxFault("K112", f'Write this value in quotes: "{src.text}"')
    return literal


# Expressions

def parse_expression(src):
    if '"' in src.text:
        raise SyntaxFault("K203", "A quoted text cannot be inside a calculation.")
    tokens, position = [], 0
    for m in re.finditer(r"[()]|(?<![^ ])[-+*/](?![^ ])", src.mask):
        tokens += [src[position:m.start()].strip(), m[0]]
        position = m.end()
    tokens.append(src[position:].strip())
    reader = _Tokens([t for t in tokens if t])
    result = reader.sum(0)
    if reader.peek() is not None:
        raise SyntaxFault("K203", f"'{reader.shown()}' cannot be here in a calculation; an operation may be missing in between.")
    return result


class _Tokens:
    def __init__(self, items):
        self.items, self.position = items, 0

    def peek(self):
        return self.items[self.position] if self.position < len(self.items) else None

    def shown(self):
        token = self.peek()
        return token.text if isinstance(token, Src) else token

    def next(self):
        self.position += 1
        return self.items[self.position - 1]

    def sum(self, depth):
        return self._chain(("+", "-"), self.product, depth)

    def product(self, depth):
        return self._chain(("*", "/"), self.factor, depth)

    def _chain(self, operators, operand, depth):
        left = operand(depth)
        while self.peek() in operators:
            left = BinOp(self.next(), left, operand(depth))
        return left

    def factor(self, depth):
        token = self.peek()
        if isinstance(token, Src):
            return _operand(self.next())
        if token != "(":
            where = f"Before '{token}'" if token else "At the end of the calculation"
            raise SyntaxFault("K203", f"{where} a number or a column is missing.")
        if depth == _MAX_DEPTH:
            raise SyntaxFault("K203", "The calculation has too many nested parentheses.")
        self.next()
        inside = self.sum(depth + 1)
        if self.peek() != ")":
            raise SyntaxFault("K203", "A parenthesis in the calculation is not closed.")
        self.next()
        return inside


def _operand(src):
    if not src.text.startswith("["):
        literal = _literal(src.text, src.notes)
        if not isinstance(literal.value, str):
            return literal
    return Field(parse_name(src))
