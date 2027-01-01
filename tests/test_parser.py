import re
import unicodedata
from datetime import date

import pytest

from kostur import ast
from kostur.explain import explain
from kostur.parser import parse_library, parse_task
from kostur.program import Program
from kostur.values import Format
from tests.spec_tables import ROOT

WEEKLY = next(b for b in re.findall(r"^```task\n(.*?)^```$", (ROOT / "docs/language/examples.md").read_text("utf-8"), re.M | re.S)
              if b.startswith("Weekly"))


def codes(text, parse=parse_task, **kw):
    return [(d.line, d.code) for d in parse(text, **kw)[1]]


def do(*steps):
    return "T\nDo\n" + "\n".join("  " + s for s in steps)


def steps(*lines):
    task, found = parse_task(do(*lines))
    assert found == []
    return task.steps


def test_weekly_task():
    task, found = parse_task(WEEKLY)
    assert found == []
    assert task.title == "Weekly collection follow-up"
    assert [i.name for i in task.imports] == ["excel", "email", "en-us"]
    assert task.when == ast.When("monday", None, 9, 0, line=4)
    assert [(u.kind, u.name) for u in task.uses][-2:] == [("file", "collection.xlsx"), ("step", "Email")]
    assert len(task.steps) == 13
    assert [a.name for a in task.approvals] == ["Email"]
    assert [p.column for p in task.problems] == ["E-mail"]
    choose, email = task.steps[5], task.steps[12]
    assert isinstance(choose, ast.Choose) and len(choose.cases) == 2
    assert (email.name, email.once_per, email.every_days) == ("Email", "E-mail", 7)
    assert [a.name for a in email.args] == ["to", "subject", "body"]
    assert email.args[1].value == ast.Quoted("Payment reminder")


def test_encoding_and_line_ends():
    clean = parse_task(WEEKLY)
    messy = b"\xef\xbb\xbf" + unicodedata.normalize("NFD", WEEKLY).replace("\n", "\r\n").encode()
    assert parse_task(messy) == clean
    assert codes(b"\xff\xfe") == [(1, "K101")]


def test_all_errors_at_once():
    assert codes(do("Open a.x", "Keep a", "Show", "Sort a", 'Add b: "{"')) == [(4, "K203"), (6, "K203"), (7, "K108")]


def test_invalid_step_keeps_its_place():
    task, _ = parse_task(do("Open a.x", "Keep a", "Show"))
    assert [type(s).__name__ for s in task.steps] == ["Open", "Invalid", "Show"]


@pytest.mark.parametrize("text, expected", [
    ("", [(1, "K102")]),
    ("Do\n  Show", [(1, "K102")]),
    ("T", [(1, "K105")]),
    ("T\nDo", [(2, "K105")]),
    ("T\nDo x\n  Show", [(2, "K104")]),
    ("T\nUse a.x\nImport b\nDo\n  Show", [(3, "K103")]),
    ("T\nUse a.x\nUse b.x\nDo\n  Show", [(3, "K103")]),
    ("T\nUse\nDo\n  Show", [(2, "K104")]),
    ("T\nUse rapor\nDo\n  Show", [(2, "K107")]),
    ("T\nImport Excel\nDo\n  Show", [(2, "K107")]),
    ("T\nDo\nShow", [(3, "K104")]),
    ("T\n  Show\nDo\n  Show", [(2, "K104")]),
    ("T\nDo\n  keep a is b", [(3, "K104")]),
    ("T\nDo\n  Step X", [(3, "K202")]),
    ("T\nFormat\nDo\n  Show", [(2, "K202")]),
    ("T\nWhen\nDo\n  Show", [(2, "K104")]),
    ("T\nDo\n  Show\nAsk me Save", [(4, "K104")]),
    ("T\nDo\n  Show\nProblem a is empty", [(4, "K104")]),
    ("T\nDo\n  Show\n  \"x\" otherwise", [(4, "K104")]),
])
def test_sections(text, expected):
    assert codes(text) == expected


def test_lowercase_verb_gets_a_hint():
    assert "Keep" in parse_task(do("keep a is b"))[1][0].message


@pytest.mark.parametrize("text, when", [
    ("every day at 09:00", ast.When("day", None, 9, 0, line=2)),
    ("every weekday at 9:05", ast.When("weekday", None, 9, 5, line=2)),
    ("every Monday at 09:00", ast.When("monday", None, 9, 0, line=2)),
    ("every sunday at 23:59", ast.When("sunday", None, 23, 59, line=2)),
    ("every month on day 1 at 08:00", ast.When("month", 1, 8, 0, line=2)),
    ("every   month on day 28 at 0:00", ast.When("month", 28, 0, 0, line=2)),
])
def test_when(text, when):
    task, found = parse_task(f"T\nWhen {text}\nDo\n  Show")
    assert found == []
    assert task.when == when


@pytest.mark.parametrize("text", [
    "every Monday", "at 09:00", "every Monday at 25:00", "every Monday at 09:60", "every Monday at 9",
    "every Monday at 9:5", "every month on day 29 at 08:00", "every month on day 0 at 08:00",
    "every month at 08:00", "every Day at 09:00", "every Pazartesi at 09:00", "every Monday at 09:00 sharp", "new email in Inbox",
])
def test_when_not_understood(text):
    task, found = parse_task(f"T\nWhen {text}\nDo\n  Show")
    assert [(d.line, d.code) for d in found] == [(2, "K113")]
    assert text in found[0].message
    assert task.when is None


@pytest.mark.parametrize("text, sentence", [
    ("every day at 09:00", "When: every day 09:00 (to set it up: kostur schedule)"),
    ("every weekday at 09:00", "When: every weekday 09:00 (to set it up: kostur schedule)"),
    ("every Monday at 09:00", "When: every Monday 09:00 (to set it up: kostur schedule)"),
    ("every month on day 1 at 08:00", "When: day 1 of every month 08:00 (to set it up: kostur schedule)"),
])
def test_when_explained(text, sentence):
    task, _ = parse_task(f"T\nWhen {text}\nDo\n  Show")
    assert sentence in explain(Program(task, (), {}, None), date(2026, 12, 31)).splitlines()


def test_verbs():
    found = steps("Open alt/a.x", "Call it b c", "Match with b c by k", "Sort by a, highest first", "Total t by a, b as c",
                  "Count by a as n", "Show", "Save as o.x", "Only a, [b, c]")
    assert found[2] == ast.Match(ast.TableRef("name", "b c"), "k", line=5)
    assert found[3] == ast.Sort("a", True, line=6)
    assert found[4] == ast.Total("t", ("a", "b"), "c", line=7)
    assert found[8] == ast.Only(("a", "b, c"), line=11)


@pytest.mark.parametrize("line, code", [
    ("Open", "K203"), ("Call x", "K203"), ("Call it a.x", "K107"), ("Match with a.x", "K203"), ("Keep", "K203"),
    ("Add a", "K203"), ("Add a:", "K203"), ('Add a: "x" y', "K203"), ("Sort by a, lowest first", "K203"),
    ("Total a", "K203"), ("Count a", "K203"), ("Show all", "K203"), ("Save o.x", "K203"), ("Save as o", "K107"),
    ("Only", "K203"), ("Open ../a.x", "K402"), ("5 a", "K104"),
])
def test_bad_patterns(line, code):
    assert codes(do(line)) == [(3, code)]


@pytest.mark.parametrize("cases, expected", [
    ([], [(3, "K205")]),
    (['"a" when x is 1'], [(3, "K205")]),
    (['"a" otherwise', '"b" when x is 1'], [(5, "K205")]),
    (['"a" otherwise', '"b" otherwise'], [(5, "K205")]),
    (['"a" when', '"b" otherwise'], [(4, "K203")]),
    (['"a"', '"b" otherwise'], [(4, "K203")]),
    (['"a" when x is 1', "# note", "", '"b" otherwise'], []),
])
def test_choose(cases, expected):
    assert codes(do("Choose d", *cases)) == expected


def test_word_keeps_its_fault_for_later():
    [word] = steps("Email E-posta to Mesaj")
    assert word.name == "Email" and word.fault.code == "K203" and word.fault.line == 3
    assert steps("Email once per a every 0 days")[0].fault.code == "K203"
    assert steps("Email once per a")[0].fault is None


def test_word_fields():
    [word] = steps("Extract", "from Açıklama", r'pattern "F-\d{3}"', "days 60", "to E-posta")
    assert word.args[1].value == ast.Quoted(r"F-\d{3}")
    assert word.args[2].value.raw == "60"
    assert (word.args[3].name, word.args[3].value) == ("to", ast.Field("E-posta"))
    task, found = parse_task(do("Email", "to", "subject a"))
    assert [d.code for d in found] == ["K203"] and task.steps[0].broken


def test_warning_for_three_decimals():
    task, found = parse_task(do("Keep a over 1.250"))
    assert [d.code for d in found] == ["U03"] and isinstance(task.steps[0], ast.Keep)


LIB = """Library tahsilat
Import regex

Step Overdue
  due column
  days number
  late new column
Do
  Keep due before today
  Add late: today - due

Step Mask
  from column
  into new column
Native calculate with mask, gives text

File .x
Native read with x, write with y

Format
  decimal "."
  thousands ""
  date "YYYY-MM-DD"
  yes "ja"
  no "nein"
"""


def lib_codes(text, file="t.lib"):
    return codes(text, parse_library, file=file)


def test_library():
    library, found = parse_library(LIB, "tahsilat.lib")
    assert found == []
    overdue, mask = library.steps
    assert [(p.name, p.type) for p in overdue.params] == [("due", "column"), ("days", "number"), ("late", "new column")]
    assert len(overdue.body) == 2
    assert (mask.body.job, mask.body.driver, mask.body.result) == ("calculate", "mask", "text")
    assert (library.files[0].extension, library.files[0].reader, library.files[0].writer) == ("x", "x", "y")
    assert library.format == Format(".", "", "YYYY-MM-DD", "ja", "nein")


@pytest.mark.parametrize("text, expected", [
    ("Step A\nDo\n  Show", [(1, "K602")]),
    ("Library other\nStep A\nDo\n  Show", [(1, "K602")]),
    ("Library t", [(1, "K602")]),
    ("Library t\nStep A", [(2, "K602")]),
    ("Library t\nStep A\nDo", [(3, "K602")]),
    ("Library t\nStep A\nDo\n  Keep x", [(4, "K602")]),
    ("Library t\nStep a\nDo\n  Show", [(2, "K602")]),
    ("Library t\nStep A\n  x thing\nDo\n  Show", [(3, "K602")]),
    ("Library t\nStep A\nNative run with x", [(3, "K602")]),
    ("Library t\nFile x\nNative read with x", [(2, "K602")]),
    ("Library t\nFile .x\nNative read with x, read with y", [(3, "K602")]),
    ("Library t\nUse a.x\nStep A\nDo\n  Show", [(2, "K602")]),
    ("Library t\nStep A\n  x text\n  x text\nDo\n  Show", [(4, "K608")]),
    ("Library t\nStep A\n  to text\nDo\n  Show", [(3, "K608")]),
    ("Library t\nStep A\n  today date\nDo\n  Show", [(3, "K608")]),
    ("Library t\nStep A\n  to column\nNative send with x", [(3, "K608")]),
    ("Library t\nStep A\n  a text\nNative calculate with x, gives text", [(2, "K608")]),
    ("Library t\nFormat\n  decimal \",\"", [(2, "K609")]),
])
def test_library_faults(text, expected):
    assert lib_codes(text) == expected


def format_with(**changes):
    fields = dict(decimal=",", thousands=".", date="DD.MM.YYYY", yes="ja", no="nein") | changes
    return "Library t\nFormat\n" + "\n".join(f'  {k} "{v}"' for k, v in fields.items())


@pytest.mark.parametrize("changes", [
    dict(decimal=";"), dict(thousands=","), dict(thousands="x"), dict(date="DD.MM/YYYY"), dict(date="DD.MM.YY"),
    dict(date="DD.DD.YYYY"), dict(yes=""), dict(yes="NEIN"), dict(yes="no"), dict(no="yes"), dict(extra="x"),
])
def test_format_faults(changes):
    assert {c for _, c in lib_codes(format_with(**changes))} == {"K609"}


def test_format_ok():
    assert lib_codes(format_with()) == [] == lib_codes(format_with(thousands=" ", date="MM/DD/YYYY"))


def test_second_format_in_one_library():
    assert "K604" in [c for _, c in lib_codes(format_with() + "\n" + format_with().split("\n", 1)[1])]
