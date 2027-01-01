"""E09-T08: `Summarize` with one line for each result (spec 11.17)."""
import random
from datetime import date, timedelta
from decimal import Decimal as D

import pytest

from kostur.explain import explain
from kostur.verbs.summarize import _RESULTS
from tests.memory import World, task

ROWS = ["row|who|amount|day|city|as", "1|A|10|01.01.2026|Van|1", "2|B|5||Van|2", "3|A||05.01.2026|Van|3", "4|A|20|03.01.2026|Bursa|4",
        "5||1|02.01.2026|Van|5", "6|C||  |Van|6"]
EVERY = "total amount as t\naverage amount as a\nhighest amount as h\nlowest amount as l\nlatest day as new\n" \
        "earliest day as old\ncount as n"


def summarize(head, lines):
    return head + "".join(f"\n  {line}" for line in lines.splitlines())


def compute(steps, table=ROWS, libs=None, imports="mem"):
    compiled, _, tables = World({"a.mem": table}, libs).compute(task(f"Open a.mem\n{steps}", imports))
    return tables[-1].columns, [tuple(row.values.values()) for row in tables[-1].rows], compiled.report.sorted()


def faults(steps, table=ROWS):
    """The errors, with the line counted from the one after `Open` as 1."""
    return [(d.line - 5, d.code, d.message) for d in World({"a.mem": table}).check(task(f"Open a.mem\n{steps}")).report.errors]


# C1

def test_e09_t08_c1_one_row_of_each_group_with_the_columns_in_the_order_of_the_lines():
    columns, rows, _ = compute(summarize("Summarize by who", EVERY))
    assert columns == ("who", "t", "a", "h", "l", "new", "old", "n")
    assert rows == [("A", D(30), D(15), D(20), D(10), date(2026, 1, 5), date(2026, 1, 1), D(3)),
                    ("B", D(5), D(5), D(5), D(5), None, None, D(1)),
                    (None, D(1), D(1), D(1), D(1), date(2026, 1, 2), date(2026, 1, 2), D(1)),
                    ("C", D(0), None, None, None, None, None, D(1))]
    assert compute(summarize("Summarize by who", "count as n\ntotal amount as t"))[0] == ("who", "n", "t")


def test_e09_t08_c1_several_groups_and_names_in_brackets():
    columns, rows, _ = compute(summarize("Summarize by city, who", "total [as] as [by city]"))
    assert columns == ("city", "who", "by city")
    assert rows == [("Van", "A", D(4)), ("Van", "B", D(2)), ("Bursa", "A", D(4)), ("Van", None, D(5)), ("Van", "C", D(6))]


def test_e09_t08_c1_without_by_there_is_one_row():
    assert compute(summarize("Summarize", "total amount as t\nlatest day as new\ncount as n"))[1] == [(D(36), date(2026, 1, 5), D(6))]
    assert compute(summarize("Summarize", EVERY), ["amount|day"])[1:] == ([(D(0), None, None, None, None, None, D(0))], [])


def test_e09_t08_c1_later_steps_use_the_new_columns():
    steps = summarize("Summarize by who", "total amount as t\nlatest day as new")
    steps += "\nKeep new after 02.01.2026\nAdd half: t / 2\nAdd next: new + 1 days"
    assert compute(steps)[1] == [("A", D(30), date(2026, 1, 5), D(15), date(2026, 1, 6))]


def test_e09_t08_c1_lines_and_comments_may_stand_between():
    assert compute("Summarize by who\n  # the debt\n\n  total   amount   as   t")[0] == ("who", "t")


def test_e09_t08_c1_explain_tells_every_line():
    steps = summarize("Summarize by who", "total amount as t\nlatest day as d\ncount as n")
    text = explain(World({"a.mem": ROWS}).check(task(f"Open a.mem\n{steps}")).program, date(2026, 12, 31))
    assert "For each who: 't' is the total of 'amount', 'd' is the latest 'day', 'n' is the number of rows; only these columns" in text


# C2

def alone(what, column, by, name):
    """The task that gets the same value without `Summarize`."""
    if what == "count":
        return f"Count{by} as {name}"
    if what in ("total", "average"):
        return f"{what.capitalize()} {column}{by} as {name}"
    per = by.replace("by", "per")
    return f"Keep {column} is not empty and who is not empty\nKeep {what} {column}{per}"


@pytest.mark.parametrize("seed", range(60))
def test_e09_t08_c2_each_line_gives_the_value_of_the_verb_alone(seed):
    rng = random.Random(seed)
    table = ["who|amount|day", "Ali|1|01.01.2026"]  # the first row gives the columns their types
    for _ in range(rng.choice([1, 5, 40])):
        day = date(2026, 1, 1) + timedelta(rng.randrange(30))
        table.append("|".join([rng.choice(["Ali", "Işık", "İnci", "ali"]), rng.choice(["", str(rng.randrange(-50, 50))]),
                               rng.choice(["", f"{day:%d.%m.%Y}"])]))
    by = rng.choice([" by who", ""])
    words = rng.sample(["count", *_RESULTS], 7)
    column = {"count": "", "latest": "day", "earliest": "day"}
    lines = "\n".join(f"{w} {column.get(w, 'amount')} as x{i}".replace("  ", " ") for i, w in enumerate(words))
    columns, rows, _ = compute(summarize(f"Summarize{by}", lines), table)
    for index, word in enumerate(words):
        name = column.get(word, "amount")
        other, found, _ = compute(alone(word, name, by, "x"), table)
        value = other.index("x" if "x" in other else name)
        single = {row[0] if by else None: row[value] for row in found}
        together = {row[0] if by else None: row[columns.index(f"x{index}")] for row in rows}
        # a group without any filled cell has no row in the choice, and an empty cell here
        assert together == {key: single.get(key) for key in together} and set(single) <= set(together), (word, table)


# C3

def test_e09_t08_c3_a_name_given_twice():
    ((line, code, message),) = faults(summarize("Summarize by who", "total amount as x\ncount as n\naverage amount as x"))
    assert (line, code) == (4, "K308") and "'x' is given twice" in message


def test_e09_t08_c3_a_name_of_the_groups():
    ((line, code, message),) = faults(summarize("Summarize by who", "count as n\ntotal amount as who"))
    assert (line, code) == (3, "K308") and "'who'" in message


@pytest.mark.parametrize("line, code, part", [
    ("total city as x", "K303", "only numbers can be totalled"), ("average day as x", "K303", "only numbers can be averaged"),
    ("highest day as x", "K303", "write 'latest' instead of 'highest'"),
    ("earliest amount as x", "K303", "write 'lowest' instead of 'earliest'"),
    ("latest city as x", "K303", "only on a date column"), ("total no as x", "K301", "There is no column 'no'"),
    ("lowest who as x", "K303", "'lowest'"), ("total amount, row as x", "K107", "amount, row")])
def test_e09_t08_c3_a_line_of_the_wrong_type_or_without_its_column(line, code, part):
    found = faults(summarize("Summarize by who", f"count as n\n{line}\ncount as m"))
    assert [(at, kind) for at, kind, _ in found] == [(3, code)] and part in found[0][2]


def test_e09_t08_c3_a_column_that_is_also_a_group():
    found = faults(summarize("Summarize by amount, day", "total amount as x\nlatest day as y"))
    assert [(at, code) for at, code, _ in found] == [(2, "K308"), (3, "K308")]


def test_e09_t08_c3_every_wrong_line_is_reported_and_the_steps_after_it_are_still_checked():
    steps = summarize("Summarize by who", "total city as x\nhighest day as y\ncount as n") + "\nKeep n over 1\nKeep gone is 1"
    assert [(at, code) for at, code, _ in faults(steps)] == [(2, "K303"), (3, "K303"), (6, "K301")]


@pytest.mark.parametrize("steps", ["Summarize by who", "Summarize", "Summarize by who\nShow", "Summarize by who\n  # nothing\nShow"])
def test_e09_t08_c3_without_lines(steps):
    ((line, code, message),) = faults(steps)
    assert (line, code) == (1, "K203") and "total <column> as <new-column>" in message


@pytest.mark.parametrize("line, part", [
    ("total amount", "The result needs a name: total amount as total amount"), ("count", "The result needs a name: count as count"),
    ("total amount as", "total amount as total amount"), ("highest [as]", "highest [as] as highest as"),
    ("median amount as x", "not with 'median'"), ("sum amount as x", "Write 'total' instead of 'sum': total amount as x"),
    ("newest day as x", "Write 'latest' instead of 'newest': latest day as x"), ("count amount as x", "takes no column: count as x"),
    ("total as x", "total <column> as <new-column>"), ("total amount by who as x", "written once, on the line of Summarize"),
    ("total amount as x by who", "written once, on the line of Summarize"), ("total", "total <column> as <new-column>")])
def test_e09_t08_c3_a_line_that_does_not_fit_shows_what_to_write(line, part):
    ((at, code, message),) = faults(summarize("Summarize by who", f"{line}\ncount as n") + "\nKeep n over 1")
    assert (at, code) == (2, "K203") and part in message


@pytest.mark.parametrize("head, code", [
    ("Summarize who", "K203"), ("Summarize by", "K203"), ("Summarize by gone", "K301"), ("Summarize by who, who", "K308")])
def test_e09_t08_c3_the_line_of_summarize_itself(head, code):
    assert [(at, found) for at, found, _ in faults(summarize(head, "count as n"))] == [(1, code)]


def test_e09_t08_c3_a_line_outside_summarize():
    ((_, code, message),) = faults("Show\n  highest amount as x")
    assert code == "K104" and "under Summarize" in message


# C4

def test_e09_t08_c4_the_notice_names_the_line_of_the_result():
    notices = compute(summarize("Summarize by who", "count as n\ntotal amount as t\nlatest day as new\ntotal row as r"))[2]
    assert [(d.line - 5, d.code) for d in notices] == [(3, "B11"), (4, "B11")]
    assert notices[0].message == ("2 rows were left out of the total 't' because 'amount' is empty: a.mem rows 4, 7. "
                                  "If an empty cell means 0, write this line first: Fill amount with 0")
    assert notices[1].message == "2 rows were left out of the latest 'new' because 'day' is empty: a.mem rows 3, 7."


def test_e09_t08_c4_no_notice_when_the_cells_are_filled():
    assert compute("Fill amount with 0\n" + summarize("Summarize by who", "average amount as a\nlowest amount as l\ncount as n"))[2] == []


def test_e09_t08_c4_in_a_library_step_the_notice_names_the_line_of_the_library():
    libs = {"own": "Library own\n\nStep     Sum\n  who    column\n  what   column\n  n      new column\n  into   new column\nDo\n"
                   "  Summarize by who\n    count as n\n    total what as into\n"}
    columns, rows, notices = compute("Sum\n  who  who\n  what  amount\n  n     n\n  into  debt", libs=libs, imports="mem, own")
    assert columns == ("who", "n", "debt") and rows[0] == ("A", D(3), D(30))
    (notice,) = notices
    assert notice.where.endswith("own.lib, line 11") and "'debt'" in notice.message and "Fill" not in notice.message
