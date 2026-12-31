"""Reading tables (spec 7) and column types (6.2)."""
from datetime import date, datetime, time
from decimal import Decimal

import pytest

from kostur.errors import Fault
from kostur.table import build_table


def build(*rows):
    return build_table("a.mem", list(enumerate(rows, 1)))


def test_title_rows_above_the_header_are_dropped():
    table, _, _ = build(["2026 Listesi", None], [None, None], ["Ad", "Tutar"], ["Ali", 5])
    assert table.columns == ("Ad", "Tutar")
    assert [r.values for r in table.rows] == [{"Ad": "Ali", "Tutar": Decimal(5)}]
    assert table.rows[0].origin == {("a.mem", 4)}


def test_header_tie_takes_the_uppermost_and_no_data_is_fine():
    table, _, _ = build(["Ad", "Kod"])
    assert table.columns == ("Ad", "Kod") and not table.rows
    assert build(["Ad", "Kod"], ["Ali", "x"])[0].columns == ("Ad", "Kod")


@pytest.mark.parametrize("rows", [[], [[None, "  "]], [[1, 2], [3, 4]]])
def test_no_header(rows):
    with pytest.raises(Fault) as fault:
        build(*rows)
    assert fault.value.code == "K405"


def test_repeated_header_after_cleaning():
    with pytest.raises(Fault) as fault:
        build(["Ad", " Ad\n"], ["x", "y"])
    assert fault.value.code == "K406"


def test_column_without_header():
    table, _, notices = build(["Ad", None, "Kod", None], ["Ali", 7, "x"])
    assert table.columns == ("Ad", "Kod")
    assert [code for code, _ in notices] == ["B07"]


def test_raw_cells():
    table, schema, _ = build(["a", "b", "c", "d", "e"], [0.1 + 0.2, datetime(2026, 1, 2, 3), time(9, 5), True, None])
    assert list(table.rows[0].values.values()) == [Decimal("0.3"), date(2026, 1, 2), "09:05", True, None]
    assert list(schema.types.values()) == ["number", "date", "text", "yes/no", "empty"]


def test_mixed_column_names_both_rows():
    _, schema, _ = build(["Tutar", "x"], ["5", "a"], ["beş", "b"])
    assert schema.types["Tutar"] == "mixed"
    assert "2. satırda sayı" in schema.examples["Tutar"] and "3. satırda metin" in schema.examples["Tutar"]


def test_code_column_is_text():
    table, schema, _ = build(["Kod", "x"], ["001", "a"], ["002", "a"], ["123", "a"])
    assert schema.types["Kod"] == "text"
    assert [r.values["Kod"] for r in table.rows] == ["001", "002", "123"]


def test_short_rows_are_padded():
    assert build(["a", "b"], ["x"])[0].rows[0].values == {"a": "x", "b": None}
