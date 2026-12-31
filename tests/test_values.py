from datetime import date
from decimal import Decimal

import pytest

from kostur.errors import Diagnostic, SyntaxFault
from kostur.values import (Format, Kind, RelativeDay, canonical, fold, key_text, kind_of, parse_literal, read_text_cell, render)
from tests.spec_tables import rows


def expected(text):
    kind, _, value = text.partition(" ")
    return {"Number": lambda: Decimal(value), "Date": lambda: date.fromisoformat(value),
            "Bool": lambda: value == "yes", "Text": lambda: value}[kind]()


@pytest.mark.parametrize("written, result", rows("17.1"))
def test_task_literals(written, result):
    if result.startswith("K"):
        with pytest.raises(SyntaxFault) as fault:
            parse_literal(written)
        assert fault.value.code == result
    else:
        value = parse_literal(written)
        assert (type(value), value) == (type(expected(result)), expected(result))


@pytest.mark.parametrize("cell, result", rows("17.2"))
def test_cell_texts(cell, result):
    value = read_text_cell(cell)
    assert (type(value), value) == (type(expected(result)), expected(result))


def test_relative_days():
    assert parse_literal("today") == RelativeDay(0)
    assert parse_literal("30 days ago").resolve(date(2026, 12, 31)) == date(2026, 12, 1)
    assert parse_literal("Today") == "Today"
    with pytest.raises(SyntaxFault, match="K110"):
        parse_literal("100001 days ago")


def test_number_suggestion_in_message():
    with pytest.raises(SyntaxFault, match="1250.50"):
        parse_literal("1.250,50")


def test_empty_cell():
    assert read_text_cell("  \t") is None
    assert kind_of(None) is Kind.EMPTY


@pytest.mark.parametrize("value, shown, key", [
    (Decimal("12500.5"), "12.500,50", "12500,5"),
    (Decimal("700"), "700", "700"),
    (Decimal("700.00"), "700", "700"),
    (Decimal("4.999"), "5", "4,999"),
    (Decimal("0.125"), "0,13", "0,125"),
    (Decimal("-0.001"), "0", "-0,001"),
    (Decimal("-1234567.5"), "-1.234.567,50", "-1234567,5"),
    (Decimal("1E+3"), "1.000", "1000"),
    (date(2026, 1, 5), "05.01.2026", "05.01.2026"),
    (True, "evet", "evet"),
    ("Aydın", "Aydın", "Aydın"),
    (None, "", ""),
])
def test_rendering(value, shown, key):
    assert (render(value), canonical(value)) == (shown, key)


def test_fold():
    assert fold("İSTANBUL") == fold("istanbul") == fold("ISTANBUL") == fold("ıstanbul")


def test_diagnostic_text_and_order():
    first, second = Diagnostic(2, "K203", "a"), Diagnostic(10, "K104", "b")
    assert str(first) == "Satır 2: a [K203]"
    assert sorted([second, first]) == [first, second]
    assert first.is_error and not Diagnostic(1, "U03", "x").is_error


US = Format(decimal=".", thousands=",", date="MM/DD/YYYY", yes="yes", no="no")


@pytest.mark.parametrize("cell, result", rows("17.6"))
def test_cell_texts_en_us(cell, result):
    value = read_text_cell(cell, US)
    assert (type(value), value) == (type(expected(result)), expected(result))


def test_rendering_en_us():
    assert render(Decimal("12500.5"), US) == "12,500.50"
    assert canonical(Decimal("12500.5"), US) == "12500.5"
    assert render(date(2026, 1, 5), US) == "01/05/2026"
    assert render(True, US) == "yes"


def test_key_text_ignores_format():
    assert [key_text(v) for v in (Decimal("1.50"), date(2026, 1, 5), True, "a")] == ["1.5", "2026-01-05", "yes", "a"]
