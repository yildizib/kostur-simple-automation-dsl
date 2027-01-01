"""E09-T05: `Fill`, numbers in `Choose`, `month of`, `year of` and days (spec 9.1, 11.6, 11.15)."""
import random
from datetime import date, timedelta
from decimal import Decimal

import pytest

from tests.memory import World, task

ROWS = ["row|amount|paid|city|due|code|nothing|mixed", "1|100|40|Van|31.03.2027|001||5", "2|200||||002||x", "3|7||Bursa|31.12.2026|||"]
D = Decimal


def world(table=ROWS, libs=None, **more):
    return World({"a.mem": table}, libs, **more)


def column(steps, name, table=ROWS, libs=None, imports="mem"):
    """The cells of one column after the steps."""
    columns, rows = world(table, libs).table(task(f"Open a.mem\n{steps}", imports))
    return [row[columns.index(name)] for row in rows]


def found(steps, table=ROWS, libs=None, imports="mem"):
    return [(d.code, d.message) for d in world(table, libs).check(task(f"Open a.mem\n{steps}", imports)).report.sorted()]


def refused(steps, code, *parts, **more):
    (got, message), = found(steps, **more)
    assert got == code, message
    for part in parts:
        assert part in message


# C1

@pytest.mark.parametrize("value, name, cells", [
    ("0", "paid", [D(40), D(0), D(0)]), ("12.50", "paid", [D(40), D("12.5"), D("12.5")]),
    ("unknown", "city", ["Van", "unknown", "Bursa"]), ('"Van, Bursa"', "city", ["Van", "Van, Bursa", "Bursa"]),
    ('"000"', "code", ["001", "002", "000"]), ('"{{x}}"', "city", ["Van", "{x}", "Bursa"]),
    ("today", "due", [date(2027, 3, 31), date(2026, 12, 31), date(2026, 12, 31)]),
    ("no", "nothing", [False] * 3), ("0", "nothing", [D(0)] * 3)])
def test_e09_t05_c1_fill_changes_only_the_empty_cells(value, name, cells):
    assert column(f"Fill {name} with {value}", name) == cells


def test_e09_t05_c1_the_other_columns_and_the_order_stay():
    before, after = (world().table(task(f"Open a.mem\n{step}", "mem")) for step in ("Show", "Fill paid with 0"))
    assert before[0] == after[0]
    assert [row[:2] + row[3:] for row in before[1]] == [row[:2] + row[3:] for row in after[1]]


@pytest.mark.parametrize("step, code, part", [
    ('Fill paid with "0"', "K303", "Write it without quotes: 0"), ("Fill paid with none", "K303", "but none is text"),
    ("Fill paid with today", "K303", "is number, but today is date"), ("Fill code with 0", "K303", 'Write it in quotes: "0"'),
    ("Fill due with 0", "K303", "is date, but 0 is number"), ("Fill mixed with 0", "K304", "mixed"),
    ("Fill payd with 0", "K301", "Did you mean 'paid'?"), ("Fill city with code", "K315", 'write "code"'),
    ("Fill city with [code]", "K203", "not the column [code]"), ('Fill city with "{code}"', "K203", "fixed value"),
    ('Fill city with ""', "K203", "empty text"), ("Fill city with Van, Bursa", "K112", '"Van, Bursa"'),
    ("Fill paid with 1,5", "K109", "1.5"), ("Fill paid", "K203", "Fill <column> with <value>"),
    ("Fill with 0", "K203", "Fill <column> with <value>"), ('Fill city with "a" b', "K203", "extra text")])
def test_e09_t05_c1_what_cannot_be_filled_is_refused(step, code, part):
    refused(step, code, part)


def test_e09_t05_c1_a_filled_column_can_be_calculated_with_and_gives_no_notice():
    steps = "Fill paid with 0\nAdd rest: amount - paid\nFill nothing with 1\nAdd more: nothing + 1"
    assert column(steps, "rest") == [60, 200, 7] and column(steps, "more") == [2, 2, 2]
    assert found(steps) == []


def test_e09_t05_c1_a_library_fills_with_its_parameter():
    libs = {"own": "Library own\n\nStep     Complete\n  which   column\n  value   number\nDo\n  Fill   which with value\n"}
    assert column("Complete\n  which  paid\n  value  3", "paid", libs=libs, imports="mem, own") == [40, 3, 3]


# C2

def test_e09_t05_c2_numbers_in_choose_can_be_calculated_with():
    steps = "Choose rate\n  0.05 when amount over 150\n  -1 when amount under 10\n  0 otherwise\nAdd part: amount * rate"
    assert column(steps, "rate") == [D(0), D("0.05"), D(-1)]
    assert column(steps, "part") == [D(0), D(10), D(-7)]


def test_e09_t05_c2_a_number_in_quotes_stays_a_text():
    steps = 'Choose rate\n  "0.05" when amount over 150\n  "0" otherwise'
    assert column(steps, "rate") == ["0", "0.05", "0"]
    refused(steps + "\nAdd part: amount * rate", "K305")


@pytest.mark.parametrize("first, last", [("0.05", '"none"'), ('"much"', "0")])
def test_e09_t05_c2_numbers_and_texts_are_not_mixed(first, last):
    refused(f"Choose rate\n  {first} when amount over 50\n  {last} otherwise", "K303", first, last, "on every line")


@pytest.mark.parametrize("result, code, part", [
    ("paid", "K203", '"paid"'), ("5%", "K203", '"5%"'), ("yes", "K203", '"yes"'), ("0,05", "K109", "0.05"),
    ("2026-01-01", "K203", "quotes")])
def test_e09_t05_c2_other_values_without_quotes_are_refused(result, code, part):
    refused(f"Choose rate\n  {result} when amount over 50\n  0 otherwise", code, part)


def test_e09_t05_c2_a_number_is_not_taken_for_a_column_of_that_name():
    assert column("Choose x\n  2026 when row is 1\n  0 otherwise", "x", ["row|2026", "1|7"]) == [D(2026)]


def test_e09_t05_c2_the_notice_about_empty_cells_asks_for_a_number():
    compiled, _, _ = world().compute(task("Open a.mem\nChoose x\n  1 when paid over 50\n  0 otherwise", "mem"))
    (notice,) = compiled.report.sorted()
    assert notice.code == "B08" and notice.message.endswith("write this line first: <number> when paid is empty")


# C3

def test_e09_t05_c3_month_and_year_of_a_date():
    assert column("Add m: month of due", "m") == ["2027-03", None, "2026-12"]
    assert column("Add y: year of due", "y") == ["2027", None, "2026"]
    assert column("Add y: year of [due]\nKeep y is 2027", "y") == ["2027"]


@pytest.mark.parametrize("unit", ["month", "year"])
def test_e09_t05_c3_sorting_by_them_follows_the_calendar(unit):
    rng = random.Random(5)
    days = [date(2019, 1, 1) + timedelta(days=rng.randrange(4000)) for _ in range(300)]
    table = ["day"] + [f"{d:%d.%m.%Y}" for d in days]
    got = column(f"Add part: {unit} of day\nSort by part", "day", table)
    keys = [(d.year, d.month if unit == "month" else 0) for d in got]
    assert keys == sorted(keys) and sorted(got) == sorted(days)


def test_e09_t05_c3_rows_are_grouped_by_them():
    table = ["day|amount", "31.12.2026|1", "01.12.2026|2", "01.12.2027|4"]
    steps = "Add m: month of day\nTotal amount by m as amount"
    assert world(table).table(task(f"Open a.mem\n{steps}", "mem"))[1] == [("2026-12", D(3)), ("2027-12", D(4))]


def test_e09_t05_c3_an_empty_date_is_named():
    compiled, _, _ = world().compute(task("Open a.mem\nAdd m: month of due", "mem"))
    assert [(d.code, d.message) for d in compiled.report.sorted()] == [
        ("B09", "'m' is empty in 1 row because 'due' is empty: a.mem row 3.")]


@pytest.mark.parametrize("value, code, part", [
    ("month of amount", "K303", "'month of' needs a date column; the column 'amount' is number"), ("year of city", "K303", "text"),
    ("month of", "K203", "date column"), ("month of dui", "K301", "'due'"), ("month of due + 1", "K305", "text and number")])
def test_e09_t05_c3_other_uses_are_refused(value, code, part):
    refused(f"Add m: {value}", code, part)


def test_e09_t05_c3_a_column_of_that_name_needs_brackets():
    table = ["month of birth|birth|30 days", "May|01.05.1990|8"]
    refused("Add m: month of birth", "K315", "[month of birth]", table=table)
    refused("Add m: birth + 30 days", "K315", "[30 days]", table=table)
    assert column("Add m: [month of birth]", "m", table) == ["May"]
    assert column("Add m: month of [birth]", "m", table) == ["1990-05"]
    assert column("Add m: [30 days] + 1", "m", table) == [D(9)]


def test_e09_t05_c3_a_library_gets_the_column_as_a_parameter():
    libs = {"own": "Library own\n\nStep     Monthly\n  day     column\n  into    new column\nDo\n  Add    into: month of day\n"}
    steps = "Add month of due: month of due\nMonthly\n  day   due\n  into  m"
    assert column(steps, "m", libs=libs, imports="mem, own") == ["2027-03", None, "2026-12"]


# C4

@pytest.mark.parametrize("value, cells", [
    ("due - 3 days", [date(2027, 3, 28), None, date(2026, 12, 28)]), ("due + 30 days", [date(2027, 4, 30), None, date(2027, 1, 30)]),
    ("due + 3 days - 5 days", [date(2027, 3, 29), None, date(2026, 12, 29)]),
    ("due + 0 days", [date(2027, 3, 31), None, date(2026, 12, 31)]),
    ("today + 7 days", [date(2027, 1, 7)] * 3), ("(due - 1 days) - today", [D(89), None, D(-1)]), ("nothing + 1 days", [None] * 3)])
def test_e09_t05_c4_days_move_a_date(value, cells):
    assert column(f"Add d: {value}", "d") == cells


@pytest.mark.parametrize("value, code, part", [
    ("due - 3", "K305", "For days write: due - 3 days"), ("due + 30", "K305", "For days write: due + 30 days"),
    ("3 + due", "K305", "For days write: due + 3 days"), ("[due] - 3", "K305", "For days write: [due] - 3 days"),
    ("due + amount", "K305", "such as: due + 30 days"), ("due - 1.5", "K305", "such as: due - 30 days"),
    ("3 days + due", "K305", "Write the date first: due + 3 days"), ("due + 1 day", "K203", "'1 day' cannot be written"),
    ("due + 2 weeks", "K203", "whole number of days"), ("due + 2.5 days", "K203", "whole number of days"),
    ("amount + 3 days", "K305", "amount is number"), ("3 days", "K305", "only after a date"), ("due * 3 days", "K305", "only after a date"),
    ("due + 100001 days", "K110", "beyond the calendar")])
def test_e09_t05_c4_without_the_word_days_the_right_line_is_shown(value, code, part):
    refused(f"Add d: {value}", code, part)


def test_e09_t05_c4_a_result_outside_the_calendar_names_the_row():
    compiled, ctx, _ = world(["day", "01.01.2026", "31.12.9999"]).compute(task("Open a.mem\nAdd d: day + 1 days", "mem"))
    (fault,) = compiled.report.errors
    assert ctx is None and fault.code == "K110" and "day + 1 days (a.mem row 3)" in fault.message


def test_e09_t05_every_new_line_is_explained():
    from kostur.explain import explain
    steps = "Fill paid with 0\nAdd d: due - 3 days\nAdd m: month of due\nChoose rate\n  0.05 when amount over 50\n  0 otherwise"
    said = explain(world().check(task(f"Open a.mem\n{steps}", "mem")).program, date(2026, 12, 31))
    for sentence in ("Empty cells in the column 'paid' become 0.", "due - 3 days", "month of due", "then 0.05", "if none applies, 0"):
        assert sentence in said
