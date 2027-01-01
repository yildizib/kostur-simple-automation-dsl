"""E09-T02: comparing two columns of a row, and words that are a value and a column (spec 8.2, 8.3)."""
import pytest

from kostur.values import other_spellings, parse_literal
from tests.memory import World, task
from tests.test_conditions import explained

ROWS = ["row|amount|paid|city|delivery|due|paid on",
        "1|100|40|Van|VAN|01.12.2026|05.12.2026", "2|100|100|Van|Bursa|10.12.2026|10.12.2026",
        "3|100|150|İzmir|izmir|20.12.2026|15.12.2026", "4|100||Van||31.12.2026|", "5|||||||"[:-1]]


def world(table=ROWS, **libraries):
    return World({"a.mem": table, **libraries})


def kept(condition, verb="Keep"):
    _, found = world().table(task(f"Open a.mem\n{verb} {condition}"))
    return [str(row[0]) for row in found]


def errors(step, table=ROWS):
    return [(d.code, d.message) for d in world(table).check(task(f"Open a.mem\n{step}")).report.sorted()]


# C1

@pytest.mark.parametrize("condition, numbers", [
    ("paid under amount", ["1"]), ("paid over amount", ["3"]), ("paid at least amount", ["2", "3"]), ("paid at most amount", ["1", "2"]),
    ("paid on after due", ["1"]), ("paid on before due", ["3"]), ("paid under [amount]", ["1"]),
    ("paid under amount or paid is empty", ["1", "4", "5"]), ("paid under amount and city is Van", ["1"])])
def test_e09_t02_c1_after_an_order_word_the_name_of_a_column_is_the_column(condition, numbers):
    assert kept(condition) == numbers


def test_e09_t02_c1_it_works_in_remove_and_choose_too():
    assert kept("paid under amount", "Remove") == ["2", "3", "4", "5"]
    _, rows = world().table(task('Open a.mem\nChoose state\n  "short" when paid under amount\n  "fine" otherwise\nOnly state'))
    assert [row[0] for row in rows] == ["short", "fine", "fine", "fine", "fine"]


def test_e09_t02_c1_a_name_that_is_not_a_column_is_k301():
    assert [code for code, _ in errors("Keep paid under amuont")] == ["K301"]


def test_e09_t02_c1_a_limit_on_both_sides_asks_for_and():
    (code, message), = errors("Keep paid over 10 under amount")
    assert code in ("K112", "K107") and "under" in message


def test_e09_t02_c1_explain_says_that_it_is_a_column():
    assert explained("paid under amount") == "paid is under the column 'amount'"
    assert explained("paid on after due") == "paid on is after the column 'due'"


# C2

@pytest.mark.parametrize("condition, numbers", [
    ("delivery is [city]", ["1", "3"]), ("delivery is not [city]", ["2", "4", "5"]),
    ("paid is [amount]", ["2"]), ("paid on is [due]", ["2"])])
def test_e09_t02_c2_after_is_a_column_takes_brackets(condition, numbers):
    assert kept(condition) == numbers


def test_e09_t02_c2_without_brackets_it_is_a_value():
    assert kept("city is Van") == ["1", "2", "4"]
    assert explained("delivery is [city]") == "delivery is the same as the column 'city'"
    assert explained("delivery is not [city]") == "delivery is not the same as the column 'city'"


@pytest.mark.parametrize("condition", ["city is any of Van, [delivery]", "city is none of [delivery]", "city contains [delivery]"])
def test_e09_t02_c2_lists_and_contains_take_no_column(condition):
    (code, message), = errors(f"Keep {condition}")
    assert code == "K203" and "[delivery]" in message


def test_e09_t02_c2_two_columns_never_make_a_condition_that_is_always_true():
    assert errors("Keep city is not [delivery] or city is not Van") == []


# C3

CLASH = ["row|city|Van|no|2026|paid", "1|Van|x|1|5|evet", "2|x|x|2|6|hayır"]


@pytest.mark.parametrize("step, column, value", [
    ("Keep city is Van", "[Van]", '"Van"'), ("Keep city is not Van", "[Van]", '"Van"'),
    ("Keep city is any of Bursa, Van", "After 'is any of' no column", '"Van"'),
    ("Keep city contains Van", "After 'contains' no column", '"Van"'),
    ("Keep paid is no", "[no]", "hayır"), ("Keep row over 2026", "[2026]", "2026.0"),
    ("Add copy: no", "[no]", "hayır"), ("Add sum: row + 2026", "[2026]", "2026.0")])
def test_e09_t02_c3_a_word_that_is_a_value_and_a_column_is_refused(step, column, value):
    (code, message), = errors(step, CLASH)
    assert code == "K315" and column in message and message.endswith(f"for the value write {value}")


@pytest.mark.parametrize("step", [
    'Keep city is "Van"', "Keep city is [Van]", "Keep paid is hayır", "Keep row over 2026.0", "Keep row over [2026]",
    "Add copy: [no]", "Add copy: hayır", "Add sum: row + 2026.0", "Keep city is van"])
def test_e09_t02_c3_every_spelling_of_the_message_is_accepted(step):
    assert errors(step, CLASH) == []


LIB = ("Library l\n\nStep S\n  who text\n  low number\n  other column\n  city column\n  row column\nDo\n"
       "  Keep (city is who and row over low) or row over other\n")


def test_e09_t02_c3_a_value_given_to_a_library_step_is_never_taken_for_a_column():
    table = ["row|city|Van|2026", "1|Van|x|5", "2027|Van|x|6", "8|Bursa|x|7"]
    call = 'Open a.mem\nS\n  who "Van"\n  low 2026\n  other [2026]\n  city city\n  row row'
    found = World({"a.mem": table}, {"l": LIB}).table(task(call, "mem, l"))[1]
    assert [str(row[0]) for row in found] == ["2027", "8"]


# C4

@pytest.mark.parametrize("condition, types", [
    ("paid under city", ("number", "text")), ("city is [amount]", ("text", "number")), ("due after amount", ("date", "number")),
    ("city over delivery", ("text", "text")), ("due before paid", ("date", "number"))])
def test_e09_t02_c4_different_types_are_k303_with_both_types(condition, types):
    (code, message), = errors(f"Keep {condition}")
    assert code == "K303" and f"is {types[0]} and the column" in message and f"is {types[1]}." in message


@pytest.mark.parametrize("raw", [
    "yes", "evet", "no", "2026", "1.5", "1.25", "-3", "today", "0 days ago", "30 days ago", "31.12.2026", "2026-01-05"])
def test_e09_t02_c3_every_other_spelling_is_the_same_value(raw):
    value = parse_literal(raw)
    spellings = other_spellings(value, raw)
    assert [parse_literal(s) for s in spellings] == [value] * len(spellings)
    assert set(spellings) - {raw}
