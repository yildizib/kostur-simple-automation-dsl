"""E09-T01: conditions with several parts, limits that include the number, and lists of values (spec 4.1, 8)."""
from datetime import date

import pytest

from kostur.errors import SyntaxFault
from kostur.expr import parse_condition
from kostur.evaluate import explain_condition
from kostur.text import Src, parse_name
from tests.memory import World, task
from tests.spec_tables import ROOT, rows

ROWS = ["row|city|amount|date|paid",
        "1|Van|100|01.12.2026|evet", "2|Aydın|500|15.12.2026|hayır", "3|İzmir|900|31.12.2026|hayır", "4||||"]


def world(table=ROWS):
    return World({"a.mem": table})


def kept(condition, table=ROWS, verb="Keep"):
    _, found = world(table).table(task(f"Open a.mem\n{verb} {condition}"))
    return [str(row[0]) for row in found]


def errors(condition, table=ROWS):
    """(code, message) of every error of `check`."""
    found = world(table).check(task(f"Open a.mem\nKeep {condition}")).report.sorted()
    return [(d.code, d.message) for d in found]


def explained(condition):
    return explain_condition(parse_condition(Src.of(condition)), date(2026, 12, 31))


# C1

@pytest.mark.parametrize("condition, numbers", [
    ("paid is no and amount over 500", ["3"]),
    ("city is Van or amount over 500", ["1", "3"]),
    ("paid is no and amount over 100 and city is Aydın", ["2"]),
    ("(city is Van or city is İzmir) and paid is no", ["3"]),
    ("city is Van or (city is İzmir and paid is no)", ["1", "3"]),
    ("paid is no and (amount over 500 or (city is Aydın and amount under 501))", ["2", "3"]),
    ("((city is Van))", ["1"]),
    ("city is empty or city is Van", ["1", "4"]),
    ('city is "x and y" or city is "a (b)" or city is Van', ["1"]),
])
def test_e09_t01_c1_and_or_and_parentheses_on_one_line(condition, numbers):
    assert kept(condition) == numbers
    assert kept(condition, verb="Remove") == [n for n in "1234" if n not in numbers]


def test_e09_t01_c1_mixed_without_parentheses_shows_both_ways():
    [(code, message)] = errors("city is Van or city is İzmir and paid is no")
    assert code == "K114"
    ways = ("(city is Van or city is İzmir) and paid is no", "city is Van or (city is İzmir and paid is no)")
    assert all(way in message for way in ways)
    assert [kept(way) for way in ways] == [["3"], ["1", "3"]]


def test_e09_t01_c1_both_ways_keep_the_parentheses_that_are_there():
    [(code, message)] = errors("paid is no and (city is Van or city is İzmir) or amount over 1 and amount under 9")
    assert code == "K114"
    assert "either: (paid is no and (city is Van or city is İzmir)) or (amount over 1 and amount under 9)" in message
    assert "or: paid is no and ((city is Van or city is İzmir) or amount over 1) and amount under 9" in message
    assert errors("paid is yes and (city is Van or city is İzmir and amount over 1)")[0][0] == "K114"


@pytest.mark.parametrize("condition, result", rows("17.7"))
def test_e09_t01_c1_conditions_from_spec(condition, result):
    if result.startswith("K"):
        with pytest.raises(SyntaxFault) as fault:
            parse_condition(Src.of(condition))
        assert fault.value.code == result
        return
    found = parse_condition(Src.of(condition))
    assert found.word == "and" and len(found.parts) == (3 if "three" in result else 2)
    assert "first part" not in result or found.parts[0].word == "or"


@pytest.mark.parametrize("condition, code, part", [
    ("paid is no and", "K203", "after 'and'"), ("and paid is no", "K203", "before 'and'"),
    ("paid is no and or x is 1", "K203", "before 'or'"),
    ("(paid is no", "K203", "not closed"), ("paid is no)", "K203", "never opened"), ("()", "K203", "missing"),
    ("(paid is no) (city is Van)", "K203", "only 'and' or 'or'"), ("(paid is no) city is Van", "K203", "only 'and' or 'or'"),
    ("paid is no (city is Van)", "K203", "missing before the parenthesis"),
    ("(" * 5000 + "a is 1" + ")" * 5000, "K203", "too many"),
    ("city is Van or İzmir", "K112", "city is any of Van, İzmir"), ("city is Van and İzmir", "K112", '"Van and İzmir"'),
    ("city is not Van or İzmir", "K112", "city is none of Van, İzmir"),
    ("city is any of Van, İzmir or Aydın", "K112", "city is any of Van, İzmir, Aydın"),
    ("amount over 5 and 7", "K112", "a complete condition is needed"),
    ("Amount (USD) over 5", "K107", "[Amount (USD)]"), ("city is Van (centre)", "K112", '"Van (centre)"'),
])
def test_e09_t01_c1_an_unfinished_line_is_refused_with_the_fix(condition, code, part):
    with pytest.raises(SyntaxFault) as fault:
        parse_condition(Src.of(condition))
    assert fault.value.code == code and part in fault.value.message


def test_e09_t01_c1_every_part_is_checked_and_a_library_passes_its_values():
    assert [code for code, _ in errors("city is Van and (paid is no or amount is x)")] == ["K303"]
    assert [code for code, _ in errors("city is Van and missing is 1")] == ["K301"]
    library = "Library far\n\nStep     Far\n  place  column\n  one    text\n  limit  number\n  amount column\n  paid column\nDo\n" \
              "  Keep place is none of one, \"İzmir\" and (amount at least limit or paid is yes)\n"
    found = World({"a.mem": ROWS}, {"far": library}).table(
        task("Open a.mem\nFar\n  place city\n  one Van\n  limit 500\n  amount amount\n  paid paid", "mem, far"))[1]
    assert [str(row[0]) for row in found] == ["2"]


# C2

def test_e09_t01_c2_the_limits_include_the_number():
    assert kept("amount at least 500") == ["2", "3"] and kept("amount over 500") == ["3"]
    assert kept("amount at most 500") == ["1", "2"] and kept("amount under 500") == ["1"]
    assert kept("amount at least 500 and amount at most 500.00") == ["2"]


def test_e09_t01_c2_the_limits_are_for_numbers():
    for condition in ("date at least 01.12.2026", "city at most 5", "amount at most today"):
        assert [code for code, _ in errors(condition)] == ["K303"], condition
    [(code, message)] = errors("amount is at least 500")
    assert code == "K112" and "amount at least 500" in message


# C3

@pytest.mark.parametrize("condition, numbers", [
    ("city is any of Van, İZMİR", ["1", "3"]), ("city is none of van, izmir", ["2", "4"]),
    ("amount is any of 100, 900.0", ["1", "3"]), ("amount is none of 100, 900", ["2", "4"]),
    ("date is any of 01.12.2026, today", ["1", "3"]), ("date is none of 2026-12-01, today", ["2", "4"]),
    ("paid is any of yes", ["1"]), ("paid is none of yes", ["2", "3", "4"]), ("paid is any of yes, no", ["1", "2", "3"]),
    ('city is any of "Van", "a, b or c"', ["1"]),
])
def test_e09_t01_c3_lists_for_every_type(condition, numbers):
    assert kept(condition) == numbers


def test_e09_t01_c3_a_text_column_takes_codes_without_quotes():
    table = ["row|code", "1|001", "2|123", "3|002"]
    assert kept("code is any of 001, 123", table) == ["1", "2"]


def test_e09_t01_c3_a_comma_between_digits_is_an_error():
    [(code, message)] = errors("amount is any of 1250,50")
    assert code == "K109" and "'1250.50'" in message and "'1250, 50'" in message
    [(code, message)] = errors("amount is none of 5, 1.250,50")
    assert code == "K109" and "'1250.50'" in message
    assert errors("amount is any of 1250, 50") == []


def test_e09_t01_c3_faults_in_a_list():
    for condition, code in (("city is any of", "K203"), ("city is any of Van,", "K203"), ("city is any of Van,, İzmir", "K203"),
                            ("city is not any of Van, İzmir", "K203"), ('city is any of Van, ""', "K111"),
                            ("amount is any of 5, Van", "K303"), ('amount is any of 5, "6"', "K303")):
        assert [c for c, _ in errors(condition)] == [code], condition


# C4

@pytest.mark.parametrize("condition", [
    "city is not Aydın or city is not İzmir", "city is not Aydın or (city is not İzmir or paid is no)",
    "amount over 5 or city is none of Aydın, Van or city is not İzmir", "paid is no and (city is not Aydın or city is not İzmir)",
])
def test_e09_t01_c4_an_or_that_every_row_meets_is_refused(condition):
    [(code, message)] = errors(condition)
    assert code == "K314" and "city is none of Aydın" in message


def test_e09_t01_c4_other_forms_of_the_same_mistake():
    for condition in ("city is empty or city is not empty", "city is Van or city is not Van", "paid is yes or paid is no or paid is empty",
                      "amount is not 1 or amount is not 2"):
        assert [code for code, _ in errors(condition)] == ["K314"], condition


def test_e09_t01_c4_a_condition_that_can_fail_is_accepted():
    for condition in ("city is not Aydın or amount is not 5", "city is not Van or city is not VAN",
                      "city is none of Van, Aydın or city is not Van",
                      "city is not Aydın and city is not İzmir", "paid is yes or paid is no",
                      "city is Van or city is İzmir or city is empty", "amount is not 1 or amount is not 1.0"):
        assert errors(condition) == [], condition


def test_e09_t01_c4_the_suggested_line_keeps_the_brackets():
    [(_, message)] = errors('[Check in] is not a or [Check in] is not "b, c"', ["row|Check in", "1|a"])
    assert '[Check in] is none of a, "b, c"' in message


# C5

@pytest.mark.parametrize("name", ["Check in", "Paid at", "Saved as", "Amount per Unit", "Valid from", "Valid until", "Salt and Pepper"])
def test_e09_t01_c5_a_new_word_in_a_bare_name_needs_brackets(name):
    with pytest.raises(SyntaxFault) as fault:
        parse_name(Src.of(name))
    assert fault.value.code == "K107" and f"[{name}]" in fault.value.message
    table = [f"row|{name}", "1|5", "2|7"]
    found = world(table).check(task(f"Open a.mem\nSort by {name}")).report.sorted()
    assert [d.code for d in found] == ["K107"] and f"[{name}]" in found[0].message
    assert kept(f"[{name}] over 5", table) == ["2"]


def test_e09_t01_c5_the_words_are_only_whole_and_lowercase():
    for name in ("At", "Instance", "Asset", "perakende", "Sandal"):
        assert parse_name(Src.of(name)) == name


# C6

@pytest.mark.parametrize("condition, sentence", [
    ("a is 1 and b over 2", "a is 1 and b is over 2"),
    ("(a is 1 or b at least 2) and c at most 3", "(a is 1 or b is at least 2) and c is at most 3"),
    ("a is 1 or (b before today and c is empty)", "a is 1 or (b is before today and c is empty)"),
    ("a is any of x, y", "a is any of x, y"), ('a is none of "x, z", y', 'a is none of "x, z", y'),
    ('a contains x and a is not "b c"', 'a contains "x" and a is not b c'),
])
def test_e09_t01_c6_explain_tells_the_condition_with_its_parentheses(condition, sentence):
    assert explained(condition) == sentence


def test_e09_t01_c6_the_samples_of_both_sets_show_the_new_conditions():
    for name in ("en/report/call-first", "tr/rapor/önce-aranacaklar"):
        text = (ROOT / "samples" / f"{name}.task").read_text("utf-8")
        assert all(word in text for word in (" and (", " or ", "at least", "at most", "is none of"))
        assert " and (" in (ROOT / "tests" / "expected" / f"{name}.txt").read_text("utf-8")
