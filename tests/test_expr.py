from datetime import date
from decimal import Decimal

import pytest

from kostur.ast import BinOp, Field, Literal, Template
from kostur.errors import SyntaxFault
from kostur.expr import parse_condition, parse_expression, parse_plain, parse_template
from kostur.text import Src, parse_columns, parse_file, parse_name, parse_table
from kostur.values import RelativeDay
from tests.spec_tables import rows


def code(parse, text):
    with pytest.raises(SyntaxFault) as fault:
        parse(Src.of(text) if parse not in (parse_template, parse_plain) else text)
    return fault.value.code


@pytest.mark.parametrize("text, column, operator, value", rows("17.3"))
def test_conditions_from_spec(text, column, operator, value):
    found = parse_condition(Src.of(text))
    assert (found.column, found.operator) == (column, operator)
    assert (", ".join(getattr(v, "raw", None) or v.written for v in found.values) or "-") == value


def test_or_and_typed_literals():
    condition = parse_condition(Src.of('Tutar over 1000 or Son Ödeme before 30 days ago or ad is "a or b"'))
    assert [c.values[0].value for c in condition.parts] == [Decimal(1000), RelativeDay(30), "a or b"]
    assert [c.values[0].quoted for c in condition.parts] == [False, False, True]


@pytest.mark.parametrize("text, expected", [
    ("Keep", "K203"), ("a is", "K203"), ("is x", "K203"), ("a is not", "K203"), ("a over", "K203"),
    ("a is x or", "K203"), ('a is "x" y', "K203"), ('a is y "x"', "K203"), ('a is empty "x"', "K203"),
    ('a is ""', "K111"), ('a is "  "', "K111"), ("a is x, y", "K112"), ("a over 1.250,50", "K109"),
    ("a is x and y", "K112"), ("a is x or y", "K112"), ("a over 5 before today", "K112"),
    ("a is 31.02.2026", "K110"), ("Paid by is Ali", "K107"), ('a is "x', "K106"), ("[a is x", "K106"),
    (r'a is "\d"', "K108"),
])
def test_condition_faults(text, expected):
    assert code(parse_condition, text) == expected


def test_three_decimals_warn():
    src = Src.of("Tutar over 1.250")
    parse_condition(src)
    assert [note[0] for note in src.notes] == ["U03"]


def test_names():
    assert parse_name(Src.of("Son   Ödeme")) == "Son Ödeme"
    assert parse_name(Src.of("Tutar (TL)")) == "Tutar (TL)"
    name = parse_name(Src.of("[ Paid by ]"))
    assert name == "Paid by" and name.bracketed
    assert not parse_name(Src.of("E-posta")).bracketed
    for bad in ("", "[]", "Paid by", "a:b", "a {b}", 'a "b"', "a [b]", "[a] b"):
        assert code(parse_name, bad) == "K107"
    assert parse_columns(Src.of("a, [b, c], d")) == ["a", "b, c", "d"]
    assert code(parse_columns, "a,,b") == "K107"


def test_files_and_tables():
    assert parse_file(Src.of("alt/rapor.xlsx")) == "alt/rapor.xlsx"
    assert parse_table(Src.of("rapor.xlsx")).kind == "file"
    assert parse_table(Src.of("geciken faturalar")).kind == "name"
    assert code(parse_file, "rapor") == "K107"
    assert code(parse_table, "a.b c") == "K107"
    for bad in ("/etc/a.txt", "../a.txt", "a/../b.txt", "[C:\\a.txt]", "[a\\b.txt]"):
        assert code(parse_file, bad) == "K402"


def lit(text):
    return Literal(Decimal(text), text)


def test_expression_shape():
    a, b, c = Field("a"), Field("b"), Field("c")
    assert parse_expression(Src.of("a - b - c")) == BinOp("-", BinOp("-", a, b), c)
    assert parse_expression(Src.of("a + b * c")) == BinOp("+", a, BinOp("*", b, c))
    assert parse_expression(Src.of("(a + b) * 1.2")) == BinOp("*", BinOp("+", a, b), lit("1.2"))
    assert parse_expression(Src.of("today - Son Ödeme")) == BinOp("-", Literal(RelativeDay(0), "today"), Field("Son Ödeme"))
    assert parse_expression(Src.of("E-posta")) == Field("E-posta")
    assert parse_expression(Src.of("[2026]")) == Field("2026")
    assert parse_expression(Src.of("-5")) == lit("-5")
    assert parse_expression(Src.of("31.12.2026")) == Literal(date(2026, 12, 31), "31.12.2026")


@pytest.mark.parametrize("text, expected", [
    ("", "K203"), ("a -", "K203"), ("- a", "K203"), ("a + * b", "K203"), ("(a", "K203"), ("a)", "K203"), ("()", "K203"),
    ("(a) b", "K203"), ("a (b)", "K203"), ("(a) -b", "K203"), ('a + "x"', "K203"), ("a * 1,5", "K109"), ("a, b", "K107"),
    ("Paid by - a", "K107"), ("(" * 5000 + "a" + ")" * 5000, "K203"),
])
def test_expression_faults(text, expected):
    assert code(parse_expression, text) == expected


def test_templates():
    assert parse_template("Sayın {Müşteri}, {[Paid by]}") == Template(("Sayın ", Field("Müşteri"), ", ", Field("Paid by")))
    assert parse_template(r'{{x}} ""a""\n\\') == Template(('{x} "a"\n\\',))
    assert parse_template("") == Template(())
    for bad in ("{", "}", "{}", "{ }", "{a", r"\d", "a\\"):
        assert code(parse_template, bad) == "K108"
    assert code(parse_template, "{Paid by}") == "K107"
    assert parse_plain('{a} ""b""') == '{a} "b"'
