"""`, rounded to <n>` at the end of `Add` (spec 4.1, 9.1, 11.5)."""
from decimal import Decimal as D

import pytest

from kostur.explain import explain
from tests.memory import World, task

ROWS = ["a|b|day|note|none|x, y", "10|3|1.1.2026|u||7", "-2,345|1|2.1.2026|v||2,5", "|4|3.1.2026|w||1"]


@pytest.fixture
def world():
    return World({"a.mem": ROWS})


def last(world, steps):
    return [row[-1] for row in world.table(task("Open a.mem\n" + steps))[1]]


def fault(world, steps):
    found = [d for d in world.check(task("Open a.mem\n" + steps)).report.sorted() if d.code.startswith("K")]
    assert len(found) == 1, found
    return found[0].code, found[0].message


@pytest.mark.parametrize("steps, values", [
    ("Add r: a / b, rounded to 2", ["3.33", "-2.35", None]),
    ("Add r: a / b, rounded to 0", ["3", "-2", None]),
    ("Add r: a / b, rounded to 6", ["3.333333", "-2.345", None]),
    ("Add r: b * 0.5, rounded to 0", ["2", "1", "2"]),  # 1.5 and 0.5 go up
    ("Add r: 0 - b / 2, rounded to 0", ["-2", "-1", "-2"]),  # and away from zero below it
    ("Add r: b * 1.005, rounded to 2", ["3.02", "1.01", "4.02"]),  # no binary floating point
])
def test_e14_t01_c1_the_result_is_rounded_half_up(world, steps, values):
    assert last(world, steps) == [v and D(v) for v in values]


def test_e14_t01_c1_the_parts_are_not_rounded(world):
    assert last(world, "Keep a is 10\nAdd r: a / b * 3, rounded to 2") == [D(10)]  # 3.33 * 3 would be 9.99


def test_e14_t01_c1_later_steps_get_the_rounded_number(world):
    assert last(world, "Keep b over 1\nFill a with 10\nAdd r: a / b, rounded to 1\nTotal r as s\nOnly s") == [D("5.8")]


def test_e14_t01_c1_there_is_no_minus_zero_and_no_limit_of_size():
    world = World({"a.mem": ["a", "-0,001", "1234567890123456789012345,678"]})
    compiled, _, _ = world.compute(task("Open a.mem\nAdd r: a, rounded to 2\nSave as b.mem", use="a.mem, b.mem"))
    assert not compiled.report.sorted()
    assert [str(v) for v in last(world, "Add r: a, rounded to 2")] == ["0.00", "1234567890123456789012345.68"]


def test_e14_t01_c2_empty_stays_empty(world):
    assert last(world, "Add r: none, rounded to 2") == [None] * 3
    assert last(world, "Add r: none / b, rounded to 2") == [None] * 3


def test_e14_t01_c2_nothing_is_rounded_by_itself(world):
    assert last(world, "Keep a is 10\nAdd r: a / b") == [D("3.333333333333333333333333333")]


@pytest.mark.parametrize("end", [", rounded to 7", ", rounded to -1", ", rounded to 1.5", ", rounded to two", ", rounded to", ", rounded 2",
                                 ", round to 2", ", rounded to 2 places", ", Rounded to 2", ", rounded to 02", " rounded to 2"])
def test_e14_t01_c3_the_message_shows_the_line(world, end):
    code, message = fault(world, f"Add r: a / b{end}")
    assert code == "K203" and message.endswith("Add r: a / b, rounded to 2")


def test_e14_t01_c3_a_column_of_that_name_is_offered_in_brackets(world):
    assert "[a rounded to 2]" in fault(world, "Add r: a rounded to 2")[1]


@pytest.mark.parametrize("value, kind", [("day", "date"), ("note", "text"), ("today", "date"), ("month of day", "text"), ("yes", "yes/no")])
def test_e14_t01_c3_only_a_number_is_rounded(world, value, kind):
    code, message = fault(world, f"Add r: {value}, rounded to 2")
    assert code == "K305" and kind in message and "Delete ', rounded to 2'" in message


def test_e14_t01_c3_a_column_of_several_types_is_not_rounded():
    world = World({"a.mem": ["a", "1", "x"]})
    assert fault(world, "Add r: a, rounded to 2")[0] == "K304"


@pytest.mark.parametrize("value", ['"{a}"', ""])
def test_e14_t01_c3_a_text_or_nothing_is_not_rounded(world, value):
    code, message = fault(world, f"Add r: {value}, rounded to 2")
    assert code == "K203" and "Add r: <number column> / 3, rounded to 2" in message


@pytest.mark.parametrize("steps", [
    "Total a as s, rounded to 2", "Average a by note as s, rounded to 2", "Summarize by note\n  average a as s, rounded to 2",
    "Keep a over 3, rounded to 2", "Fill a with 3, rounded to 2", "Sort by a, rounded to 2",
    'Choose c\n  1 when a over 3, rounded to 2\n  0 otherwise'])
def test_e14_t01_c3_another_step_points_to_add(world, steps):
    found = world.check(task("Open a.mem\n" + steps)).report.sorted()[0]
    assert found.code == "K203" and "Add <new-column>: <column>, rounded to 2" in found.message


def test_e14_t01_c3_a_field_of_a_step_points_to_add():
    world = World({"a.mem": ROWS})
    steps = "Open a.mem\nDouble\n  from  a, rounded to 2\n  into  c"
    found = world.check(task(steps, imports="mem, calc")).report.sorted()
    assert found[0].code == "K203" and "rounded to 2" in found[0].message


def test_e14_t01_c3_a_comma_in_a_number_keeps_its_own_message(world):
    assert fault(world, "Add r: a * 1,5, rounded to 2")[0] == "K109"


@pytest.mark.parametrize("places, said", [(0, "a whole number"), (1, "1 decimal place"), (2, "2 decimal places")])
def test_e14_t01_c4_explain_says_it(world, places, said):
    program = world.check(task(f"Open a.mem\nAdd r: a / b, rounded to {places}")).program
    text = explain(program, world.env.today)
    assert f"The column 'r' is added: a / b, rounded to {said}." in text


def test_e14_t01_c4_a_column_with_a_comma_works_in_brackets(world):
    assert last(world, "Add r: [x, y] / 3, rounded to 1") == [D("2.3"), D("0.8"), D("0.3")]
    assert last(World({"a.mem": ["a, rounded to 2", "1"]}), "Add r: [a, rounded to 2]") == [D(1)]
    assert last(World({"a.mem": ["a, rounded to 2", "1"]}), "Keep [a, rounded to 2] is 1") == [D(1)]


def test_e14_t01_c4_a_library_rounds_with_its_parameters():
    world = World({"a.mem": ROWS}, {"rate": "Library rate\n\nStep     Share\n  part     column\n  whole    column\n  into     new column\n"
                                            "Do\n  Add into: part / whole * 100, rounded to 1\n"})
    table = world.table(task("Open a.mem\nShare\n  part  a\n  whole  b\n  into  oran", imports="mem, rate"))
    assert table[0][-1] == "oran" and [r[-1] for r in table[1]] == [D("333.3"), D("-234.5"), None]
