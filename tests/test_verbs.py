"""Checking and results of the core verbs (spec 8-11), with in-memory tables."""
from datetime import date
from decimal import Decimal as D

import pytest

from tests.memory import World, task

A = ["ad|şehir|tutar|gün|kod", "Ali|Aydın|10|1.12.2026|001", "Can||20|5.1.2027|002", "Işık|Van|30||123", "İnci|aydın|2,5|31.12.2026|7"]
B = ["kod|temsilci|şehir", "001|Selin|X", "123|Murat|Y"]


@pytest.fixture
def world():
    return World({"a.mem": A, "b.mem": B})


def column(world, steps, index=0):
    return [row[index] for row in world.table(task("Open a.mem\n" + steps))[1]]


@pytest.mark.parametrize("steps, names", [
    ("Keep şehir is Aydın", ["Ali", "İnci"]),
    ("Keep şehir is not Aydın", ["Can", "Işık"]),  # an empty cell is not Aydın
    ("Remove şehir is Aydın", ["Can", "Işık"]),
    ("Keep şehir is empty", ["Can"]),
    ("Keep tutar over 10", ["Can", "Işık"]),
    ("Keep tutar under 10 or ad contains ış", ["Işık", "İnci"]),
    ("Keep gün before today", ["Ali"]),
    ("Keep gün after today", ["Can"]),
    ("Keep gün is 31.12.2026", ["İnci"]),
    ("Keep kod is 123", ["Işık"]),
    ("Keep kod is 7", ["İnci"]),
    ("Sort by ad", ["Ali", "Can", "Işık", "İnci"]),
    ("Sort by gün", ["Ali", "İnci", "Can", "Işık"]),
    ("Sort by gün, highest first", ["Can", "İnci", "Ali", "Işık"]),
])
def test_rows(world, steps, names):
    assert column(world, steps) == names


def test_add(world):
    columns, rows = world.table(task('Open a.mem\nAdd fark: today - gün\nAdd not: "{ad}: {tutar}"\nOnly fark, not'))
    assert columns == ("fark", "not")
    assert rows == [(D(30), "Ali: 10"), (D(-5), "Can: 20"), (None, "Işık: 30"), (D(0), "İnci: 2,50")]


def test_choose_takes_the_first_true_case(world):
    steps = 'Choose sınıf\n  "çok" when tutar over 5\n  "az" when tutar over 1\n  "yok" otherwise\nOnly sınıf'
    assert column(world, steps) == ["çok", "çok", "çok", "az"]


def test_match_keeps_every_row_once(world):
    compiled, _, tables = world.compute(task("Open a.mem\nMatch with b.mem by kod\nOnly ad, temsilci, şehir"))
    assert [tuple(r.values.values()) for r in tables[-1].rows] == [
        ("Ali", "Selin", "Aydın"), ("Can", None, None), ("Işık", "Murat", "Van"), ("İnci", None, "aydın")]
    assert [d.code for d in compiled.report.sorted()] == ["B02", "B03"]


def test_match_number_with_text():
    world = World({"a.mem": ["kod|x", "123|a"], "b.mem": ["kod|y", "001|b", "123|c"]})
    assert world.table(task("Open a.mem\nMatch with b.mem by kod"))[1] == [(D(123), "a", "c")]


def test_match_repeated_key():
    world = World({"a.mem": ["k|x", "p|a"], "b.mem": ["k|y", "p|b", "p|c"]})
    assert world.run(task("Open a.mem\nMatch with b.mem by k"))[1] == ["K502"]


def test_total_and_count():
    world = World({"a.mem": ["g|n|z", "x|1|a", "y||a", "x|2|b", "|5|a"]})
    assert world.table(task("Open a.mem\nTotal n by g as n")) == (("g", "n"), [("x", D(3)), ("y", D(0)), (None, D(5))])
    assert world.table(task("Open a.mem\nCount by g as count")) == (("g", "count"), [("x", D(2)), ("y", D(1)), (None, D(1))])


def test_named_table_survives_later_steps(world):
    assert column(world, "Call it hepsi\nKeep tutar over 25\nOpen hepsi") == ["Ali", "Can", "Işık", "İnci"]


def test_a_file_is_read_once(world):
    world.table(task("Open a.mem\nOpen a.mem\nMatch with a.mem by ad"))
    assert world.reads == ["a.mem"]


@pytest.mark.parametrize("steps, code", [
    ("Keep yok is 1", "K301"), ("Open hiç", "K302"), ("Keep tutar is Ali", "K303"), ("Keep ad over 5", "K303"),
    ("Total ad by şehir as t", "K303"), ("Add x: ad * 2", "K305"), ("Add x: gün + gün", "K305"),
    ("Call it p\nCall it p", "K306"), ("Add ad: tutar", "K307"), ('Choose ad\n  "x" otherwise', "K307"),
    ("Only ad, ad", "K308"), ("Total tutar by tutar as t", "K308"), ("Total tutar by ad as tutar\nKeep şehir is empty", "K301"),
    ("Only ad\nKeep tutar over 1", "K301"),
])
def test_check_errors(world, steps, code):
    assert code in world.codes(task("Open a.mem\n" + steps))


def test_mixed_column():
    world = World({"a.mem": ["t|x", "5|a", "beş|b"]})
    for steps in ("Keep t is 5", "Sort by t", "Total t by x as t", "Add y: t * 2"):
        assert "K304" in world.codes(task("Open a.mem\n" + steps)), steps
    assert world.table(task('Open a.mem\nAdd y: "{t}"\nOnly y'))[1] == [("5",), ("beş",)]


def test_missing_column_suggests_a_name(world):
    message = str(world.check(task("Open a.mem\nKeep sehir is Van")).report.errors[0])
    assert "Did you mean 'şehir'?" in message and message.startswith("Line 6:")


def test_errors_on_different_lines_are_listed_together(world):
    report = world.check(task("Open a.mem\nKepp ad is x\nOpen a.mem\nKeep yok is 1\nOpen a.mem\nKeep ad over 5")).report
    assert [(d.line, d.code) for d in report.errors] == [(6, "K201"), (8, "K301"), (10, "K303")]


def test_unknown_schema_stays_quiet_until_the_next_open(world):
    assert world.codes(task("Open a.mem\nKeep yok is 1\nKeep yok2 is 1\nOpen a.mem\nKeep yok3 is 1")) == ["K301", "K301"]


def test_template_that_is_all_empty_is_empty(world):
    assert column(world, 'Add x: "{şehir}!"\nOnly x') == ["Aydın!", None, "Van!", "aydın!"]


def test_relative_day_uses_the_given_today():
    world = World({"a.mem": ["ad|gün", "x|21.12.2026", "y|22.12.2026"]}, today=date(2026, 12, 31))
    assert column(world, "Keep gün before 9 days ago") == ["x"]
