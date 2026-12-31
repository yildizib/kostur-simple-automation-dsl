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
        raise SyntaxFault("K108", f"Metinde '{piece}' kullanılamaz; ters eğik çizgi için \\\\ yazın.")
    return piece


def parse_plain(raw):
    return "".join(_unescape(p) for p in re.findall(r'""|\\.?|.', raw, re.S))


def parse_template(raw):
    parts = []
    for piece in _pieces(raw):
        if len(piece) > 1 and piece[0] == "{" and piece != "{{":
            inside = piece[1:-1].strip()
            if not inside:
                raise SyntaxFault("K108", "Metindeki {} boş; içine sütun adı yazın.")
            parts.append(Field(parse_name(Src.of(inside))))
            continue
        if piece in "{}":
            raise SyntaxFault("K108", f"Metinde eşi olmayan '{piece}' var; işaretin kendisi için '{piece * 2}' yazın.")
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
        notes.append(("U03", f"'{raw}' burada {raw.replace('.', ',')} demek; {whole} demek istediyseniz '{whole}' yazın."))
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
        raise SyntaxFault("K203", "Koşul şöyle yazılır: <column> is <literal>; is yerine over, under, before, after, "
                                  "contains, is empty, is not empty de olur.")
    left, rest = src.cut(found)
    operator = found[0]
    if not left:
        raise SyntaxFault("K203", f"'{operator}' kelimesinden önce sütun adı eksik.")
    column = parse_name(left)
    if operator == "is":
        if rest.text in ("empty", "not empty"):
            return Comparison(column, f"is {rest.text}")
        if rest.text == "not" or rest.mask.startswith("not "):
            operator, rest = "is not", rest[4:].strip()
    return Comparison(column, operator, _value(rest, operator))


def _value(src, operator):
    if not src:
        raise SyntaxFault("K203", f"'{operator}' kelimesinden sonra değer eksik.")
    if (inside := src.quoted) is not None:
        text = parse_plain(inside)
        if not text.strip():
            raise SyntaxFault("K111", "Boş metinle karşılaştırılamaz; 'is empty' yazın.")
        return Literal(text.strip(), text, quoted=True)
    if '"' in src.text:
        raise SyntaxFault("K203", f"Tırnaklı değerin yanında fazladan yazı var: {src.text}")
    literal = _literal(src.text, src.notes)
    if isinstance(literal.value, str):
        if src.find("and"):
            raise SyntaxFault("K112", "'and' yok; ikinci koşulu ayrı bir Keep satırına yazın. "
                                      f'Değerin parçasıysa tırnak kullanın: "{src.text}"')
        if "," in src.text or src.find(*OPERATORS):
            raise SyntaxFault("K112", f'Bu değeri tırnak içinde yazın: "{src.text}"')
    return literal


# Expressions

def parse_expression(src):
    if '"' in src.text:
        raise SyntaxFault("K203", "Hesabın içinde tırnaklı metin olmaz.")
    tokens, position = [], 0
    for m in re.finditer(r"[()]|(?<![^ ])[-+*/](?![^ ])", src.mask):
        tokens += [src[position:m.start()].strip(), m[0]]
        position = m.end()
    tokens.append(src[position:].strip())
    reader = _Tokens([t for t in tokens if t])
    result = reader.sum(0)
    if reader.peek() is not None:
        raise SyntaxFault("K203", f"Hesapta '{reader.shown()}' burada olamaz; arada bir işlem eksik olabilir.")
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
            where = f"'{token}' işaretinden önce" if token else "Hesabın sonunda"
            raise SyntaxFault("K203", f"{where} bir sayı ya da sütun eksik.")
        if depth == _MAX_DEPTH:
            raise SyntaxFault("K203", "Hesapta çok fazla iç içe parantez var.")
        self.next()
        inside = self.sum(depth + 1)
        if self.peek() != ")":
            raise SyntaxFault("K203", "Hesapta parantez kapanmamış.")
        self.next()
        return inside


def _operand(src):
    if not src.text.startswith("["):
        literal = _literal(src.text, src.notes)
        if not isinstance(literal.value, str):
            return literal
    return Field(parse_name(src))
