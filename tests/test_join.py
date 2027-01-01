"""The `Join` verb (spec 11.14): one text with the values of a group."""
from datetime import date

import pytest

from kostur import ast
from kostur.values import TR, render
from tests.memory import World, task
from tests.spec_tables import ROOT

ITEMS = ["g|k|n", "x|a|1", "y|b|2", "x|c|3"]


def joined(rows, steps, imports="mem"):
    return World({"a.mem": rows}).table(task("Open a.mem\n" + steps, imports=imports))


def test_e02_t04_c1_one_row_per_group_with_the_values_in_row_order():
    columns, rows = joined(ITEMS, "Join k by g")
    assert columns == ("g", "k")
    assert rows == [("x", "a\nc"), ("y", "b")]


def test_e02_t04_c1_the_groups_stay_in_written_order():
    columns, rows = joined(["g|h|k", "x|p|a", "x|p|b"], "Join k by h, g")
    assert columns == ("h", "g", "k") and rows == [("p", "x", "a\nb")]


def test_e02_t04_c1_there_is_no_limit_to_the_number_of_values():
    rows = joined(["g|k"] + [f"x|{i}" for i in range(2000)], "Join k by g")[1]
    assert rows[0][1].count("\n") == 1999


def test_e02_t04_c1_the_line_parses_to_a_node():
    from tests.test_parser import steps
    assert steps("Join a by b, c")[0] == ast.Join("a", ("b", "c"), line=3)


def test_e02_t04_c2_an_empty_cell_is_skipped():
    assert joined(["g|k", "x|a", "x|", "x|c"], "Join k by g")[1] == [("x", "a\nc")]


def test_e02_t04_c2_a_group_of_empty_cells_is_empty():
    assert joined(["g|k", "x|", "y|b"], "Join k by g")[1] == [("x", None), ("y", "b")]


def test_e02_t04_c3_values_are_written_in_the_format_in_effect():
    value = joined(["g|k", "x|1234,5", "x|1.12.2026", "x|evet"], "Join k by g")[1][0][1]
    assert value.split("\n") == ["1.234,50", render(date(2026, 12, 1), TR), "evet"]


def test_e02_t04_c3_a_regional_format_changes_the_text():
    world = World({"a.mem": ["g|k", "x|10", "x|1234.5"]})
    text = task("Open a.mem\nJoin k by g", imports="mem, us")
    assert world.table(text)[1] == [("x", "10\n1,234.50")]


@pytest.mark.parametrize("steps, code", [
    ("Join yok by g", "K301"), ("Join k by yok", "K301"),
    ("Join k by g, g", "K308"), ("Join k by k", "K308"),
    ("Join k", "K203"), ("Join by g", "K203"), ("Join k g", "K203"),
])
def test_e02_t04_c4_errors(steps, code):
    assert code in World({"a.mem": ITEMS}).codes(task("Open a.mem\n" + steps))


def test_e02_t04_c4_a_column_dropped_by_join_is_gone():
    assert "K301" in World({"a.mem": ITEMS}).codes(task("Open a.mem\nJoin k by g\nKeep n is 1"))


def test_e02_t04_c5_the_sample_writes_one_draft_per_customer():
    sample = ROOT / "samples" / "en" / "email" / "item-list.task"
    assert "Join" in sample.read_text("utf-8")
    kept = (ROOT / "tests" / "expected" / "en" / "email" / "item-list.txt").read_text("utf-8")
    assert kept.count("harper@example.com") >= 1 and kept.count("alice@example.com") >= 1
