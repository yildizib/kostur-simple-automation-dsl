"""Libraries, parameters and permissions (spec 10.2, 16, 17.5)."""
from decimal import Decimal as D

import pytest

from kostur.compiler import check_library
from kostur.drivers import Driver
from tests.memory import World, task

LATE = """Library gec

Step     Late
  due    column
  days   number
  late   new column
Do
  Keep   due before today
  Add    late: today - due
  Keep   late over days
"""
A = ["ad|vade|days|adres", "Ali|1.12.2026|1|ali@x", "Can|30.12.2026|2|can@x", "Ece|1.1.2027|3|ece@x"]
CALL = "Open a.mem\nLate\n  due vade\n  days 5\n  late gecikme"


def world(**libs):
    return World({"a.mem": A}, libs)


def step(name="S", params="", body="Show", library="l", imports=""):
    params = "".join(f"  {p}\n" for p in params.split(",") if p)
    body = "".join(f"  {b}\n" for b in body.splitlines())
    return f"Library {library}\n{f'Import {imports}' if imports else ''}\nStep {name}\n{params}Do\n{body}"


def test_step_equals_its_body():
    by_hand = "Open a.mem\nKeep vade before today\nAdd gecikme: today - vade\nKeep gecikme over 5"
    assert world(gec=LATE).table(task(CALL, "mem, gec")) == world().table(task(by_hand))


@pytest.mark.parametrize("change, code", [
    (("  days 5\n", ""), "K208"), (("  days 5", "  day 5"), "K207"), (("  days 5", "  days 5\n  days 6"), "K207"),
    (("  days 5", "  days beş"), "K303"), (("  due vade", "  due yok"), "K301"), (("late gecikme", "late ad"), "K307"),
    (("  due vade", "  due ad"), "K303"),
])
def test_call_errors(change, code):
    assert code in world(gec=LATE).codes(task(CALL.replace(*change), "mem, gec"))


def test_error_in_a_body_names_both_places():
    error = world(gec=LATE).check(task(CALL.replace("due vade", "due ad"), "mem, gec")).report.errors[0]
    assert error.line == 6 and error.where == "gec.lib, line 8"


def test_e10_t06_c3_a_name_in_brackets_is_the_parameter_too():
    libs = {"l": step(params="days number", body="Add p: days * 1\nAdd c: [days] * 1")}
    columns, rows = world(**libs).table(task("Open a.mem\nS\n  days 9\nOnly p, c", "mem, l"))
    assert rows == [(D(9), D(9))] * 3


def test_parameters_in_templates_and_conditions():
    libs = {"l": step(params="who text,col column", body='Keep col is who\nAdd m: "{who}/{col}"')}
    assert world(**libs).table(task('Open a.mem\nS\n  who "Can"\n  col ad\nOnly m', "mem, l"))[1] == [("Can/Can",)]


def test_names_given_inside_a_body_stay_inside():
    libs = {"l": step(body="Call it inside")}
    assert world(**libs).codes(task("Open a.mem\nS\nS\nOpen inside", "mem, l")) == ["K302"]
    assert "K302" in world(l=step(body="Open outside")).codes(task("Open a.mem\nCall it outside\nS", "mem, l"))


def test_step_that_opens_can_be_first():
    assert world(l=step(body="Open a.mem", imports="mem")).codes(task("S\nKeep ad is Ali", "l", "a.mem")) == []
    assert "K204" in world(l=step()).codes(task("S", "l", use=""))


def test_libraries_use_each_other_but_imports_are_not_passed_on():
    libs = {"a": step("Outer", body="Inner", library="a", imports="b"), "b": step("Inner", library="b")}
    assert world(**libs).codes(task("Open a.mem\nOuter", "mem, a", use="a.mem")) == []
    assert "K201" in world(**libs).codes(task("Open a.mem\nInner", "mem, a"))


@pytest.mark.parametrize("libs, imports, code", [
    ({}, "mem, yok", "K601"),
    ({"l": "Library l\nStep S\nDo\n  Kep x is 1\n"}, "mem, l", "K201"),
    ({"l": "Library l\nStep S\nDo\n  Keep x\n"}, "mem, l", "K602"),
    ({"a": step("A", library="a", imports="b"), "b": step("B", library="b", imports="a")}, "mem, a", "K603"),
    ({"a": step("A", library="a", imports="a")}, "mem, a", "K603"),
    ({"l": step(body="S")}, "mem, l", "K603"),
    ({"a": step("Same", library="a"), "b": step("Same", library="b")}, "mem, a, b", "K604"),
    ({"l": step("Keep")}, "mem, l", "K604"),
    ({}, "mem, tr, us", "K604"),
    ({"l": "Library l\nFile .mem\nNative read with mem\n"}, "mem, l", "K604"),
    ({"l": "Library l\nFile .q\nNative read with yok\n"}, "mem, l", "K605"),
    ({"l": "Library l\nStep S\n  to text\nNative send with mem\n"}, "mem, l", "K606"),
    ({"l": "Library l\nStep S\n  to text\nNative send with post\n"}, "mem, l", "K606"),
    ({"mem": step(library="mem")}, "mem", "K607"),
])
def test_loading_errors(libs, imports, code):
    calls = "\nS" if "l" in libs else ""
    assert code in world(**libs).codes(task("Open a.mem" + calls, imports))


def test_missing_import_is_suggested():
    report = world().check(task("Open a.mem\nPost\n  to adres\n  body ad", "", use="a.mem")).report
    assert [d.code for d in report.errors] == ["K401", "K201"]
    assert "Import post" in report.errors[1].message


def test_missing_library_does_not_cascade():
    assert world().codes(task("Open a.zzz\nBlah", "yok", use="a.zzz, Blah")) == ["K601"]


def test_read_only_file_type():
    libs = {"l": "Library l\nFile .q\nNative read with mem\n"}
    assert "K401" in world(**libs).codes(task("Open a.mem\nSave as x.q", "mem, l", use="a.mem, x.q"))


# Permission

SEND = "Open a.mem\nPost once per ad\n  to adres\n  body ad"
ASK = "Ask me before Post"


@pytest.mark.parametrize("text, codes", [
    (task(SEND, "mem, post", "a.mem, Post", ASK), []),
    (task(SEND, "mem, post", "a.mem", ASK), ["K310"]),
    (task(SEND, "mem, post", "a.mem, Post"), ["K311"]),
    (task(SEND.replace(" once per ad", ""), "mem, post", "a.mem, Post", ASK, "every Monday at 09:00"), ["U02"]),
    (task(SEND + SEND[10:], "mem, post", "a.mem, Post", ASK), ["K309"]),
    (task("Open a.mem", use=""), ["K310"]),
    (task("Open a.mem\nSave as a.mem", use="a.mem"), ["K312"]),
    (task("Open a.mem\nSave as b.mem\nSave as b.mem", use="a.mem, b.mem"), ["K313"]),
    (task(SEND + "\nSave as out.mem", "mem, post", "a.mem, Post, out.mem", ASK), ["K313"]),
    (task("Keep ad is x", use="a.mem"), ["U01", "U01", "K204"]),
    (task("Open a.mem", "mem, calc", "a.mem, b.mem, Post", ASK), ["U01", "U01", "U01", "U01"]),
    (task("Open a.mem", use="a.mem", extra="Problem ad is empty: skip and tell me"), ["K203"]),
    (task("Open a.mem\nDouble once per ad\n  from days\n  into x", "mem, calc", "a.mem"), ["K203"]),
])
def test_permission_rules(text, codes):
    assert world().codes(text) == codes


def test_a_library_cannot_grant_permission():
    libs = {"l": step("Notify", "adres column,ad column", body="Post\n  to adres\n  body ad", imports="post")}
    assert world(**libs).codes(task("Open a.mem\nNotify\n  adres adres\n  ad ad", "mem, l", "a.mem")) == ["K310", "K311"]
    assert world(**libs).codes(task("Open a.mem\nNotify\n  adres adres\n  ad ad", "mem, l", "a.mem, Post", ASK)) == []


# Calculating drivers

def calculate(function, gives="number"):
    found = world(l=f"Library l\nStep C\n  from column\n  into new column\nNative calculate with f, gives {gives}\n")
    found.drivers["f"] = Driver("f", params={"from": "column"}, calculate=function)
    return found.run(task("Open a.mem\nC\n  from ad\n  into x", "mem, l", "a.mem"))


@pytest.mark.parametrize("function, gives, code", [
    (lambda f: 1 / 0, "number", "K507"), (lambda f: "x", "number", "K507"), (lambda f: True, "number", "K507"),
    (lambda f: 1.5, "number", "K507"), (lambda f: object(), "text", "K507"),
])
def test_bad_drivers(function, gives, code):
    assert calculate(function, gives)[:2] == (False, [code])


def test_empty_input_skips_the_driver():
    found = World({"a.mem": ["n|x", "2|a", "|b"]})
    assert found.table(task("Open a.mem\nDouble\n  from n\n  into d\nOnly d", "mem, calc"))[1] == [(D(4),), (None,)]


# A library on its own

@pytest.mark.parametrize("text, codes", [
    (LATE.replace("Library gec", "Library l"), []),
    (step(body="Kep x is 1"), ["K201"]),
    (step(params="n text,x column", body="Keep x over n"), ["K303"]),
    (step(body="S"), ["K603"]),
    (step(body="Inner", imports="yok"), ["K601"]),
])
def test_check_library(text, codes):
    assert [d.code for d in check_library(text.encode(), "l", World().host).sorted()] == codes
