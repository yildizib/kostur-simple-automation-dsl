"""Strings, templates, conditions and expressions (spec 3.3, 4.1, 9)."""
import re
from decimal import Decimal

from .ast import BinOp, Comparison, DatePart, Days, Field, Joined, Literal, Template
from .errors import SyntaxFault
from .text import OPERATORS, Src, parse_name
from .values import MAX_DAYS, PERIODS, looks_like_thousands, parse_literal, parse_period, refuse_other_days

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
    refuse_other_days(raw)
    value = parse_literal(raw)
    if looks_like_thousands(raw):
        whole = raw.replace(".", "")
        notes.append(("U03", f"'{raw}' here means {raw.replace('.', ',')}; if you meant {whole}, write '{whole}'."))
    return Literal(value, raw)


def parse_result(src):
    """What a line of `Choose` gives: a text in quotes or a number."""
    if src.quoted is not None:
        return parse_template(src.quoted)
    literal = _literal(src.text, src.notes)
    if isinstance(literal.value, Decimal):
        return Literal(literal.value, literal.raw, given=True)
    text = f'"{src.text}"' if src and '"' not in src.text else '"<text>"'
    raise SyntaxFault("K203", f"A line of Choose begins with a text in quotes, such as {text}, or with a number.")


def parse_filling(src):
    """The fixed value of `Fill`."""
    if src.quoted is not None:
        parts = parse_template(src.quoted).parts
        if any(isinstance(p, Field) for p in parts):
            raise SyntaxFault("K203", f"Fill takes a fixed value, not a text with a column in it: {src.text}")
        text = "".join(parts).strip()
        if not text:
            raise SyntaxFault("K203", "An empty cell cannot be filled with an empty text.")
        return Literal(text, text, quoted=True)
    if '"' in src.text:
        raise SyntaxFault("K203", f"There is extra text next to the quoted value: {src.text}")
    if src.text.startswith("["):
        raise SyntaxFault("K203", f"Fill takes a fixed value, not the column {src.text}.")
    literal = _literal(src.text, src.notes)
    if isinstance(literal.value, str) and re.search(r"[,:(){}]", src.text):
        raise SyntaxFault("K112", f'Write this value in quotes: "{src.text}"')
    return literal


# Conditions

_LISTS = {"any": "is any of", "none": "is none of"}
_ORDER = ("over", "under", "at least", "at most", "before", "after", "from", "until")
_LIST_FOR = {"is": "is any of", "is any of": "is any of", "is not": "is none of", "is none of": "is none of"}


def parse_condition(src):
    reader = _ConditionReader(src)
    result = reader.condition(0)
    if reader.sign is not None:
        raise SyntaxFault("K203", "A parenthesis in the condition is closed but never opened.")
    return result


class _ConditionReader:
    """Reads `and`, `or` and parentheses. `sign` is the sign or word that ends the part just read; None at the end."""

    def __init__(self, src):
        self.src, self.end = src, 0
        self.signs = re.finditer(r"[()]|(?<![^ )])(?:and|or)(?![^ (])", src.mask)
        self._advance()

    def _advance(self):
        """Moves over the next sign; `part` is the text before it."""
        start, found = self.end, next(self.signs, None)
        self.sign = found and found[0]
        self.start, self.stop = start, found.start() if found else len(self.src.text)
        self.end = found.end() if found else self.stop
        self.part = self.src[start:self.stop].strip()

    def condition(self, depth):
        if depth > _MAX_DEPTH:
            raise SyntaxFault("K203", "The condition has too many nested parentheses.")
        parts, texts, words = [], [], []
        while True:
            start = self.start
            parts.append(self._operand(depth, parts, words))
            texts.append(self.src[start:self.stop].text.strip())
            if self.sign not in ("and", "or"):
                break
            words.append(self.sign)
            self._advance()
        if len(set(words)) == 2:
            raise SyntaxFault("K114", "'and' and 'or' on one line can be read in two ways. Use parentheses and write "
                                      f"either: {_grouped(texts, words, 'and')}  or: {_grouped(texts, words, 'or')}")
        return Joined(words[0], tuple(parts)) if words else parts[0]

    def _operand(self, depth, parts, words):
        if self.sign != "(":
            if not self.part:
                raise SyntaxFault("K203", f"A condition is missing {self._place(words)}.")
            if parts and not self.part.find(*OPERATORS):
                raise _incomplete(parts[-1], words[-1], self.part.text)
            return _comparison(self.part)
        if self.part:
            raise self._unexpected_parenthesis()
        self._advance()
        inside = self.condition(depth + 1)
        if self.sign != ")":
            raise SyntaxFault("K203", "A parenthesis in the condition is not closed.")
        self._advance()
        if self.part or self.sign == "(":
            raise SyntaxFault("K203", "After a parenthesis only 'and' or 'or' can follow in a condition.")
        return inside

    def _place(self, words):
        if self.sign:
            return f"before '{self.sign}'"
        return f"after '{words[-1]}'" if words else "here"

    def _unexpected_parenthesis(self):
        """`Tutar (TL) over 5` or `city is Van (centre)`: the parenthesis belongs to a name or a value."""
        found = self.part.find(*OPERATORS)
        closing = self.src.mask.find(")", self.stop)
        text = self.src.text[self.start:closing + 1 or None].strip()
        if not found:
            return SyntaxFault("K107", f"A name with parentheses is written in square brackets: [{text}]")
        value = text[found.end():].strip()
        if Src.of(value.partition("(")[2]).find(*OPERATORS):
            return SyntaxFault("K203", f"'and' or 'or' is missing before the parenthesis: {text}")
        return SyntaxFault("K112", f'Write this value in quotes: "{value}"')


def _grouped(texts, words, tight):
    """The line with parentheses around every run that is joined by `tight`."""
    runs, loose = [[texts[0]]], next(w for w in words if w != tight)
    for word, text in zip(words, texts[1:]):
        if word == tight:
            runs[-1].append(text)
        else:
            runs.append([text])
    return f" {loose} ".join(f"({f' {tight} '.join(run)})" if len(run) > 1 else run[0] for run in runs)


def _incomplete(before, word, text):
    """The fault for `city is Van or Bursa`, where the second part has no column."""
    message = f"After '{word}' a complete condition is needed, with a column and a word such as 'is': {text}"
    if isinstance(before, Comparison) and before.operator in _LIST_FOR and isinstance(before.values[0], Literal):
        values = [v.written for v in before.values]
        message += f". For several values write: {before.column.written} {_LIST_FOR[before.operator]} {', '.join([*values, text])}"
        if len(values) == 1 and not before.values[0].quoted:
            message += f'. If it is one value, use quotes: "{values[0]} {word} {text}"'
    return SyntaxFault("K112", message)


def _comparison(src):
    found = src.find(*OPERATORS)
    if not found:
        raise SyntaxFault("K203", "A condition is written like this: <column> is <literal>; instead of is you can use over, under, "
                                  "at least, at most, before, after, from, until, in, contains, is any of, is none of, "
                                  "is empty, is not empty.")
    left, rest = src.cut(found)
    operator = found[0]
    if not left:
        raise SyntaxFault("K203", f"A column name is missing before '{operator}'.")
    column = parse_name(left)
    if operator == "is":
        if rest.text in ("empty", "not empty"):
            return Comparison(column, f"is {rest.text}")
        if m := re.match(r"(any|none) of(?: |$)", rest.mask):
            return Comparison(column, _LISTS[m[1]], _values(rest[m.end():].strip(), _LISTS[m[1]]))
        if re.match(r"not any of(?: |$)", rest.mask):
            raise SyntaxFault("K203", f"Write 'is none of' instead of 'is not any of': {left.text} is none of {rest[11:].text}")
        if (m := rest.find(*OPERATORS)) and m.start() == 0:
            raise SyntaxFault("K112", f"Write it without 'is': {left.text} {rest.text}. "
                                      f'If it is a value, use quotes: "{rest.text}"')
        if rest.text == "not" or rest.mask.startswith("not "):
            operator, rest = "is not", rest[4:].strip()
            if rest.mask.startswith("in ") and parse_period(rest.text[3:]):
                raise SyntaxFault("K203", f"'is not in' cannot be written. Use Remove: Remove {left.text} {rest.text}")
    if operator in ("in", "from", "until") and (m := rest.find(*OPERATORS)):
        value = rest[:m.start()].strip().text
        if not (parse_period(value) if operator == "in" else value and not isinstance(parse_literal(value), str)):
            name = src.text[:found.end() + 1 + m.start()].strip()
            raise SyntaxFault("K107", f"The name '{name}' contains the word '{operator}'. If it is the name of a column, write [{name}].")
    if operator == "in":
        return Comparison(column, operator, (_period(rest),))
    return Comparison(column, operator, (_value(rest, operator),))


def _period(src):
    if src.find(*OPERATORS):
        raise SyntaxFault("K112", "Join two conditions with 'and', and write the column in each of them.")
    found = parse_period(src.text)
    if found is None:
        raise SyntaxFault("K203", f"After 'in' one of these is written: {', '.join(PERIODS)}. It is not: {src.text or 'nothing'}")
    return Literal(found, src.text)


def _values(src, operator):
    """The list after `is any of`. `1250,50` may be one number or two, so it is refused."""
    if m := re.search(r"(?<![^ ,])-?[0-9][0-9.]*,[0-9]+(?![^ ,])", src.mask):
        whole, decimals = m[0].rsplit(",", 1)
        raise SyntaxFault("K109", f"'{m[0]}' can be one number or two. Write '{whole.replace('.', '')}.{decimals}' for one number, "
                                  f"or '{whole}, {decimals}' with a space for two.")
    return tuple(_value(part, operator) for part in src.split(","))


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
    if src.text.startswith("["):
        if operator in ("is", "is not", *_ORDER):
            return Field(parse_name(src))
        raise SyntaxFault("K203", f"After '{operator}' only fixed values can be written, not the column {src.text}. "
                                  "To compare with a column use is, is not, over, under, at least, at most, before, after, from or until.")
    literal = _literal(src.text, src.notes)
    if not isinstance(literal.value, str):
        return literal
    if operator in _ORDER:
        if found := src.find(*OPERATORS):
            raise SyntaxFault("K112", f"There is a second '{found[0]}' after '{operator}'. Join two conditions with 'and', "
                                      "and write the column in each of them.")
        return Field(parse_name(src))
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
    if m := re.match(r"(month|year) of(?: |$)", src.mask):
        if not (column := src[m.end():].strip()):
            raise SyntaxFault("K203", f"After '{m[1]} of' the name of a date column is written.")
        return DatePart(m[1], parse_name(column))
    if m := re.fullmatch(r"([0-9]+) days", src.mask):
        if len(m[1]) > 9 or int(m[1]) > MAX_DAYS:
            raise SyntaxFault("K110", f"'{src.text}' goes beyond the calendar.")
        return Days(int(m[1]), src.text)
    if not src.text.startswith("["):
        literal = _literal(src.text, src.notes)
        if not isinstance(literal.value, str):
            return literal
    return Field(parse_name(src))
