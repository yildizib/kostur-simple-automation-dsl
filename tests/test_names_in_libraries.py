"""A library knows only its parameters and the columns it makes, and its names are ASCII (E10-T06, spec 16.1, 16.5)."""
import pathlib

import pytest

from kostur import cli
from kostur.compiler import check_library
from kostur.lines import parameter_name
from kostur.values import parse_literal
from tests.memory import World, task

SAMPLES = pathlib.Path(__file__).parent.parent / "samples"
ROWS = ["who|paid|debt|left|right", "A|no|5|1|1", "B|yes|6|1|2", "C|no|7|3|3"]


def library(body, params="", name="S", own="l", imports="", above=""):
    params = "".join(f"  {p}\n" for p in params.split(",") if p)
    lines = "".join(f"  {line}\n" for line in body.splitlines())
    return f"{above}Library {own}\n{f'Import {imports}' if imports else ''}\nStep {name}\n{params}Do\n{lines}"


def alone(text, name="l", **libs):
    """(line, code, message) of a library that is checked on its own."""
    return [(d.line, d.code, d.message) for d in check_library(text.encode(), name, World({}, libs).host).sorted()]


def called(text, call="S", steps="", **libs):
    return World({"a.mem": ROWS}, {"l": text, **libs}).check(task(f"Open a.mem\n{call}{steps}", "mem, l"))


# C1: ASCII names

@pytest.mark.parametrize("body, word", [
    ("Keep Ödendi is no", "Ödendi"), ("Keep [Ödendi mi] is no", "Ödendi"), ("Add borç: 1", "borç"), ("Sort by borç", "borç"),
    ("Call it özet", "özet"), ("Keep who is şube", "şube"), ("Add m: who + borç", "borç"), ("T\n  from borç", "borç"),
    ("Summarize by who\n  count as sayı", "sayı"), ("Choose m\n  \"x\" when who is şube\n  \"y\" otherwise", "şube")])
def test_e10_t06_c1_a_name_outside_ascii_is_refused(body, word):
    text = library(body, "who column")
    (_, code, message), *others = [found for found in alone(text) if found[1] != "K201"]
    assert code == "K602" and f"'{word}'" in message and "(K107)" in message and not others
    assert "K602" in [d.code for d in called(text, "S\n  who who").report.errors]


@pytest.mark.parametrize("text", [
    "Library l\n\nStep Gecikmiş\nDo\n  Show\n", "Library l\n\nStep S\n  borç column\nDo\n  Show\n",
    "Library l\nImport şube\n\nStep S\nDo\n  Show\n"])
def test_e10_t06_c1_steps_parameters_and_imports_are_ascii(text):
    found, = alone(text)
    assert found[1] == "K602" and "only the letters a-z and A-Z" in found[2]


def test_e10_t06_c1_texts_and_comments_may_have_every_letter():
    body = 'Keep who is any of "şube", "İzmir ""Çarşı"""\nAdd m: "Sayın {who}, ödeme"\nFill m with "boş"\n# borç hesabı'
    text = library(body, "who column", above="# şubelerin borçları\n")
    assert alone(text) == []
    assert called(text, "S\n  who who").ok


def test_e10_t06_c1_the_message_says_what_to_write():
    (_, _, message), = alone(library("Keep Ödendi is no"))
    assert "'odendi  column'" in message and "A text is written in quotes" in message
    (_, _, message), = alone(library("Keep who is hayır", "who column"))
    assert "Write: no" in message


@pytest.mark.parametrize("column, name", [("Ödendi", "odendi"), ("Vade Tarihi", "vade-tarihi"), ("IŞIK", "isik"), ("Check in", "check-in"),
                                          ("By", "by-column"), ("2026", "name"), ("ığüşöçİ", "igusoci"), ("Today", "today-column")])
def test_e10_t06_c1_the_suggested_parameter_can_be_written(column, name):
    assert parameter_name(column) == name
    text = library(f"Keep {name} is not empty", f"{name} column")
    assert alone(text) == [] and not isinstance(parse_literal(name), bool)


# C2: columns that were not given

@pytest.mark.parametrize("body", [
    "Keep Paid is no", "Keep who is x and Paid is no", "Keep who is [Paid]", "Add m: Paid * 2", 'Add m: "{who}: {Paid}"', "Sort by Paid",
    "Only who, Paid", "Total debt by Paid as sum", "Fill Paid with 0", "Join who by Paid", "Keep highest debt per Paid",
    "Add m: year of Paid",
    "Summarize by Paid\n  count as n", 'Choose m\n  "x" when Paid is no\n  "y" otherwise', "Add m: 1\nKeep m is 1\nKeep Paid is no",
    "Inner\n  what Paid"])
def test_e10_t06_c2_a_column_that_was_not_given_is_refused(body):
    inner = library("Keep what is not empty", "what column", "Inner", "in-it")
    text = library(body, "who column,debt column", imports="in-it")
    (_, code, message), = alone(text, **{"in-it": inner})
    assert code == "K611" and "the column 'Paid'" in message and "'paid  column'" in message and "'paid  Paid'" in message
    # the same without the data of the task, and although the data has such a column
    error, = World({"a.mem": [row.replace("paid", "Paid") for row in ROWS]}, {"l": text, "in-it": inner}).check(
        task("Open a.mem\nS\n  who who\n  debt debt", "mem, l")).report.errors
    assert (error.line, error.code, error.message) == (6, "K611", message) and error.where.startswith("l.lib, line ")


def test_e10_t06_c2_a_name_with_other_capitals_points_to_the_parameter():
    (_, code, message), = alone(library("Keep Who is x", "who column"))
    assert code == "K611" and message.endswith("Write 'who'.")


def test_e10_t06_c2_a_column_outside_ascii_in_a_text_is_refused_too():
    (_, code, message), = alone(library('Add m: "Sayın {Müşteri}"'))
    assert code == "K611" and "'musteri  column'" in message


def test_e10_t06_c2_columns_made_in_the_library_are_known():
    body = "Add both: debt * 2\nKeep both over 1\nTotal both by who as sum\nSort by sum\nAdd out: sum * 1"
    text = library(body, "who column,debt column,out new column")
    assert alone(text) == []
    compiled = called(text, "S\n  who who\n  debt debt\n  out last")
    assert compiled.ok


def test_e10_t06_c2_a_dropped_column_is_still_an_ordinary_missing_column():
    dropped = library("Add m: 1\nOnly who\nKeep m is 1", "who column")
    assert [code for _, code, _ in alone(dropped)] == ["K301"]
    early = library("Keep late is 1\nAdd late: 1", "late new column")
    assert [code for _, code, _ in alone(early)][:1] == ["K301"]
    assert [d.code for d in called(dropped, "S\n  who who").report.errors] == ["K301"]


def test_e10_t06_c2_a_library_called_twice_or_through_another_reports_once():
    inner = library("Keep Paid is no", name="Inner", own="low")
    outer = library("Inner", imports="low")
    world = World({"a.mem": ROWS}, {"l": outer, "low": inner})
    found = world.check(task("Open a.mem\nS\nS\nInner", "mem, l, low")).report.errors
    assert [(d.line, d.code, d.where) for d in found] == [(6, "K611", "low.lib, line 5")]


def test_e10_t06_c2_sample_values_raise_no_error_in_a_task():
    """Only missing columns come from the check without a caller; the rest is judged with the values of the call."""
    text = library("Keep who is any of one, two\nKeep debt at least low and debt at most high",
                   "who column,debt column,one text,two text,low number,high number")
    assert called(text, 'S\n  who who\n  debt debt\n  one A\n  two B\n  low 1\n  high 9').ok


# C3: [name]

def test_e10_t06_c3_two_column_parameters_are_compared():
    text = library("Keep one is [two]", "one column,two column")
    world = World({"a.mem": ROWS}, {"l": text})
    rows = world.table(task("Open a.mem\nS\n  one left\n  two right\nOnly who", "mem, l"))[1]
    assert rows == [("A",), ("C",)] and alone(text) == []


def test_e10_t06_c3_a_column_of_the_task_with_the_name_of_a_parameter_is_not_meant():
    text = library("Keep [left] is [right]\nAdd m: [left]", "left column,right column,m new column")
    rows = World({"a.mem": ROWS}, {"l": text}).table(task("Open a.mem\nS\n  left debt\n  right debt\n  m m\nOnly m", "mem, l"))[1]
    assert [str(row[0]) for row in rows] == ["5", "6", "7"]


def test_e10_t06_c3_without_brackets_the_message_shows_them():
    (_, code, message), = alone(library("Keep one is two", "one column,two column"))
    assert code == "K303" and "write [two]" in message


# C4: the samples

@pytest.mark.parametrize("path", sorted(SAMPLES.rglob("*.lib")), ids=lambda path: path.stem)
def test_e10_t06_c4_the_sample_libraries_follow_the_rules(path, capsys):
    assert cli.main(["check", str(path)]) == 0, capsys.readouterr()


@pytest.mark.parametrize("path, column", [("en/library/lib/report.lib", "paid"), ("tr/kütüphane/lib/rapor.lib", "odendi")])
def test_e10_t06_c4_the_task_gives_the_column_of_its_data(path, column):
    text = (SAMPLES / path).read_text("utf-8")
    assert f"  {column}" in text and f"Keep   {column} is no" in text
