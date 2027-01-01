"""E09-T07: `Total`, `Average` and `Count` with `as <new-column>` (spec 11.8, 11.9)."""
import re
from datetime import date
from decimal import Decimal as D

import pytest

from kostur.explain import explain
from tests.memory import World, task
from tests.spec_tables import ROOT

ROWS = ["row|who|amount|paid|count|[x]", "1|A|10||1|a", "2|B|5||2|b", "3|A|||3|c", "4|A|20|7|4|d", "5||1|2|5|e"]
NO_ROWS = ["who|amount"]


def result(step, table=ROWS, libs=None, imports="mem"):
    """(columns, rows, notices)."""
    compiled, _, tables = World({"a.mem": table}, libs).compute(task(f"Open a.mem\n{step}", imports))
    rows = [tuple(row.values.values()) for row in tables[-1].rows]
    return tables[-1].columns, rows, [(d.code, d.message) for d in compiled.report.sorted()]


def refusal(step, table=ROWS):
    (fault,) = World({"a.mem": table}).check(task(f"Open a.mem\n{step}")).report.sorted()
    return fault.code, fault.message


# C1

@pytest.mark.parametrize("line, shown", [
    ("Total amount by who", "Total amount by who as amount"), ("Average amount by who, row", "Average amount by who, row as amount"),
    ("Count by who", "Count by who as count"), ("Total amount", "Total amount as amount"), ("Average  amount", "Average amount as amount"),
    ("Count", "Count as count"), ("Total [paid as] by [who]", "Total [paid as] by [who] as [paid as]"),
    ("Total amount by who as", "Total amount by who as amount"), ("Count as", "Count as count"),
    ("Count by count", "Count by count as number of rows")])
def test_e09_t07_c1_without_a_name_the_message_shows_the_complete_line(line, shown):
    code, message = refusal(line)
    assert code == "K203" and message.endswith(f": {shown}")
    assert refusal_codes(shown) <= {"K301"}  # only the made-up column [paid as] is missing


def refusal_codes(line):
    return {d.code for d in World({"a.mem": ROWS}).check(task(f"Open a.mem\n{line}")).report.errors}


@pytest.mark.parametrize("line, shown", [
    ("Total amount as debt by who", "Total amount by who as debt"),
    ("Average amount as debt by who, row", "Average amount by who, row as debt"),
    ("Count as n by who", "Count by who as n")])
def test_e09_t07_c1_as_comes_last(line, shown):
    code, message = refusal(line)
    assert code == "K203" and message.endswith(f": {shown}") and not refusal_codes(shown)


@pytest.mark.parametrize("line", [
    "Total", "Total by who as x", "Total as x", "Total amount by as x", "Average", "Average by who", "Count amount as x",
    "Count amount by who as x", "Count by as x", "Count by", "Total amount as by who", "Total amount as x by"])
def test_e09_t07_c1_a_line_with_a_missing_part_shows_the_pattern(line):
    code, message = refusal(line)
    assert code == "K203" and message.startswith("It is written like this:") and "as <new-column>" in message


@pytest.mark.parametrize("line, columns, rows", [
    ("Total amount by who as debt", ("who", "debt"), [("A", D(30)), ("B", D(5)), (None, D(1))]),
    ("Total amount by who as amount", ("who", "amount"), [("A", D(30)), ("B", D(5)), (None, D(1))]),
    ("Average amount by who as paid", ("who", "paid"), [("A", D(15)), ("B", D(5)), (None, D(1))]),
    ("Count by who as [number by who]", ("who", "number by who"), [("A", D(3)), ("B", D(1)), (None, D(1))]),
    ("Count by paid, who as n", ("paid", "who", "n"), [(None, "A", D(2)), (None, "B", D(1)), (D(7), "A", D(1)), (D(2), None, D(1))])])
def test_e09_t07_c1_the_result_has_the_name_that_was_given(line, columns, rows):
    assert result(line)[:2] == (columns, rows)


def test_e09_t07_c1_the_named_column_is_used_in_later_steps():
    assert result("Total amount by who as debt\nKeep debt over 4\nSort by debt")[1] == [("B", D(5)), ("A", D(30))]
    assert refusal("Total amount by who as debt\nKeep amount over 4")[0] == "K301"


# C2

@pytest.mark.parametrize("line, value", [("Total amount as all", D(36)), ("Average amount as all", D(9)), ("Count as all", D(5))])
def test_e09_t07_c2_without_by_the_whole_table_gives_one_row(line, value):
    assert result(line)[:2] == (("all",), [(value,)])


@pytest.mark.parametrize("line, value", [("Total amount as all", D(0)), ("Average amount as all", None), ("Count as all", D(0))])
@pytest.mark.parametrize("table, before", [(NO_ROWS, ""), (ROWS, "Keep row over 99\n")])
def test_e09_t07_c2_an_empty_table_gives_one_row_too(table, before, line, value):
    assert result(before + line, table) == (("all",), [(value,)], [])


@pytest.mark.parametrize("verb", ["Total amount", "Average amount", "Count"])
def test_e09_t07_c2_with_by_an_empty_table_stays_empty(verb):
    assert result(f"{verb} by who as x", NO_ROWS) == (("who", "x"), [], [])


def test_e09_t07_c2_a_message_about_that_one_row_says_where_it_comes_from():
    compiled, _, _ = World({"a.mem": NO_ROWS}).compute(task("Open a.mem\nCount as n\nAdd x: 1 / n"))
    (fault,) = compiled.report.errors
    assert fault.code == "K501" and "(a table without rows)" in fault.message


# C3

@pytest.mark.parametrize("verb, what", [("Total", "total"), ("Average", "average")])
def test_e09_t07_c3_empty_cells_are_left_out_and_named(verb, what):
    _, rows, notices = result(f"{verb} paid by who as sum")
    assert rows == [("A", D(7)), ("B", D(0) if verb == "Total" else None), (None, D(2))]
    assert notices == [("B11", f"3 rows were left out of the {what} 'sum' because 'paid' is empty: a.mem rows 2, 3, 4. "
                               "If an empty cell means 0, write this line first: Fill paid with 0")]


def test_e09_t07_c3_the_line_in_the_notice_answers_it():
    assert result("Fill paid with 0\nAverage paid as mean") == (("mean",), [(D("1.8"),)], [])


@pytest.mark.parametrize("step", ["Count by who as n", "Count as n", "Count by paid as n"])
def test_e09_t07_c3_count_counts_rows_and_gives_no_notice(step):
    assert result(step)[2] == [] and sum(row[-1] for row in result(step)[1]) == 5


def test_e09_t07_c3_a_column_without_any_value():
    table = ["who|nothing", "A|", "A|"]
    assert result("Total nothing by who as t", table)[1] == [("A", D(0))]
    assert result("Average nothing by who as t", table)[1] == [("A", None)]
    assert [code for code, _ in result("Average nothing as t", table)[2]] == ["B11"]


def test_e09_t07_c3_inside_a_library_step_the_notice_shows_no_line_to_write():
    libs = {"own": "Library own\n\nStep     Sum\n  what   column\n  result  new column\nDo\n  Total  what as result\n"}
    columns, rows, notices = result("Sum\n  what  paid\n  result  all", libs=libs, imports="mem, own")
    assert (columns, rows) == (("all",), [(D(9),)])
    ((code, message),) = notices
    assert code == "B11" and "'paid' is empty" in message and "write this line" not in message


@pytest.mark.parametrize("step, code", [
    ("Average who as x", "K303"), ("Average amount by amount as x", "K308"), ("Average no as x", "K301"),
    ("Average amount by who, who as x", "K308")])
def test_e09_t07_c3_an_average_is_checked_like_a_total(step, code):
    assert refusal(step)[0] == code and refusal(step.replace("Average", "Total"))[0] == code


# C4

@pytest.mark.parametrize("line", ["Total amount by who as who", "Average amount by row, who as who", "Count by who, row as who"])
def test_e09_t07_c4_the_new_name_cannot_be_among_the_groups(line):
    code, message = refusal(line)
    assert code == "K308" and "'who'" in message and "after 'as'" in message


# C5

# The numbers of the results before the change.
NUMBERS = {
    "basics/debt-report": ["'M1' (General) | 15500.5 (General)", "'M2' (General) | 6300 (General)", "'M5' (General) | 2200 (General)",
                           "'M4' (General) | 700 (General)"],
    "basics/payment-status": ["no        6", "yes       1"],
    "report/representative-report": ["'Sam' (General) | 20300.5 (General)", "None (General) | 2200 (General)",
                                     "'Mia' (General) | 700 (General)"],
    "report/urgency": ["urgent        1", "reminder      2", "warning       2"],
    "email/weekly-collection": ["you have 12,500.50 USD", "you have 4,800 USD"]}


@pytest.mark.parametrize("name", NUMBERS)
def test_e09_t07_c5_the_numbers_of_the_samples_are_the_same(name):
    kept = (ROOT / "tests" / "expected" / "en" / f"{name}.txt").read_text("utf-8").split("=== run")[1]
    places = [kept.find(number) for number in NUMBERS[name]]
    assert -1 not in places and places == sorted(places)


WRITTEN = [*(ROOT / "samples").rglob("*.task"), *(ROOT / "samples").rglob("*.lib"), *(ROOT / "libs").rglob("*.lib"), ROOT / "README.md",
           ROOT / "samples" / "README.md", *(ROOT / "docs" / "language").glob("*.md"), *(ROOT / "docs" / "skills").rglob("*.md")]


def without_a_name(text):
    """The step lines, and the lines in backticks, that total or count without `as`; `Total ...` in a sentence is no line."""
    lines = re.findall(r"^ +((?:Total|Average|Count) +\S.*)$", text, re.M) + re.findall(r"`((?:Total|Average|Count) [^`]+)`", text)
    return [line for line in lines if " as " not in line and not re.match(r"\w+ \.\.\.", line)]


def test_e09_t07_c5_every_sample_and_document_uses_the_form_with_as():
    found = {(path.name, line) for path in WRITTEN for line in without_a_name(path.read_text("utf-8"))}
    # This row of the spec is about the line that is refused.
    assert found == {("spec.md", "Total Tutar by Müşteri")}


@pytest.mark.parametrize("line, sentence", [
    ("Average amount by who, row as mean",
     "For each who, row, the average of 'amount' is written to the column 'mean'; only these columns remain."),
    ("Total amount as all", "For the whole table, the total of 'amount' is written to the column 'all'; only this one row remains."),
    ("Count by who as n", "For each who, the number of rows is written to the column 'n'; only these columns remain.")])
def test_e09_t07_c5_explain_names_the_new_column(line, sentence):
    assert sentence in explain(World({"a.mem": ROWS}).check(task(f"Open a.mem\n{line}")).program, date(2026, 12, 31))
