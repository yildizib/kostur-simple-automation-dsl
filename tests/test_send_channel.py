"""`Send <channel>`: a step that says itself that it really sends (spec 11.12, 13, 16.1, 16.2)."""
import re
from pathlib import Path

import pytest

from kostur import ast
from kostur.compiler import Host, compile_task
from kostur.env import MemoryEnvironment
from kostur.parser import parse_library, parse_task
from kostur_libs import LIBRARIES
from tests.memory import World, task
from tests.test_std import DRIVERS

ROOT = Path(__file__).resolve().parents[1]
LETTER = "Library letter\n\nChannel  letter\n  to       text\n  body     text\nNative   send with post\n"
SEND = "Open a.mem\nSend letter once per who\n  to who\n  body \"Hello {who}\""
USE, ASK = "a.mem, Send letter", "Ask me before Send letter"
MAIL = 'Open a.csv\nSend email once per ad\n  to adres\n  subject "x"\n  body "Sayın {ad}"'


def world(libs=None, **options):
    w = World({"a.mem": ["who", "a@x", "b@x"]}, libs, answers=["y"] * 3, **options)
    w.standard.libs["letter"] = LETTER
    return w


def shipped(text):
    """The errors of a task with the real libraries; nothing is run."""
    host = Host(MemoryEnvironment({"a.csv": "ad;adres\nIşık;isik@x.com\n".encode()}), DRIVERS, LIBRARIES)
    return [(d.line, d.code, d.message) for d in compile_task(text.encode(), host).report.sorted()]


def messages(w, text):
    return [(d.line, d.code, d.message) for d in w.check(text).report.sorted()]


# C1

def test_e11_t01_c1_send_works_without_an_import_and_asks():
    w = world()
    assert w.run(task(SEND, "mem", USE, ASK))[:2] == (True, [])
    assert w.sent == [("a@x", "Hello a@x"), ("b@x", "Hello b@x")] and len(w.env.asked) == 1


def test_e11_t01_c1_the_email_channel_has_its_three_fields():
    assert shipped(task(MAIL, "", "a.csv, Send email", "Ask me before Send email")) == []
    found = shipped(task(MAIL.replace('  subject "x"\n', ""), "", "a.csv, Send email", "Ask me before Send email"))
    assert [(line, code) for line, code, _ in found] == [(5, "K208")] and "subject" in found[0][2]


def test_e11_t01_c1_the_three_places_name_it_the_same_way():
    found, errors = parse_task(task(SEND, "mem", "a.mem,  Send   letter", "Ask me  before  Save,  Send  letter").encode())
    assert not errors and [(u.kind, u.name) for u in found.uses] == [("file", "a.mem"), ("step", "Send letter")]
    assert [a.name for a in found.approvals] == ["Save", "Send letter"]
    step = found.steps[1]
    assert isinstance(step, ast.Word) and (step.name, step.once_per, step.every_days) == ("Send letter", "who", None)


@pytest.mark.parametrize("line", ["Send", "Send once per who", "Send Letter", "Send [letter]", 'Send "letter"', "Send mektupçu"])
def test_e11_t01_c1_a_send_without_a_channel_shows_the_pattern(line):
    found = messages(world(), task(SEND.replace("Send letter once per who", line), "mem", USE, ASK))
    shown = [text for _, code, text in found if code in ("K203", "K201")]
    assert shown and ("Send <channel>" in shown[0] or "The known ones: Send letter" in shown[0])


# C2

def test_e11_t01_c2_import_smtp_is_refused_and_shows_what_to_write():
    old = 'Open a.csv\nEmail once per ad\n  to adres\n  subject "x"\n  body "y"'
    found = shipped(task(old, "smtp", "a.csv, Email", "Ask me before Email"))
    assert found[0][:2] == (2, "K610")
    assert "Delete the Import line; where 'Email' stood" in found[0][2] and "write: Send email" in found[0][2]
    assert (6, "K201", "'Email' is not a known step. To see what would be sent, write: Draft email; to really send: Send email") in found
    both = shipped(task(old, "smtp, tr", "a.csv, Email", "Ask me before Email"))
    assert "Write: Import tr; where 'Email' stood" in both[0][2] and "write: Send email" in both[0][2]


def test_e11_t01_c2_what_the_message_says_works():
    new = task(MAIL, "tr", "a.csv, Send email", "Ask me before Send email")
    assert not [code for _, code, _ in shipped(new) if code[0] == "K"]


# C3

def test_e11_t01_c3_use_and_ask_me_are_both_needed():
    assert [(c, m) for _, c, m in messages(world(), task(SEND, "mem", "a.mem", ASK))] == [
        ("K310", "'Send letter' is not allowed; add Send letter to the Use line.")]
    assert ("K311", "Sending needs approval; add: Ask me before Send letter") in [
        (c, m) for _, c, m in messages(world(), task(SEND, "mem", USE))]


def test_e11_t01_c3_a_library_gives_no_permission():
    inside = {"remind": "Library remind\n\nStep     Remind\n  who      column\nDo\n"
                        "  Send letter once per who\n    to who\n    body \"x\"\n"}
    text = "Open a.mem\nRemind\n  who who"
    assert sorted(world(inside).codes(task(text, "mem, remind", "a.mem"))) == ["K310", "K311"]
    assert world(inside).codes(task(text, "mem, remind", "a.mem, Remind", "Ask me before Save"))[:2] == ["K310", "K311"]
    w = world(inside)
    assert w.run(task(text, "mem, remind", USE, ASK))[0] and len(w.sent) == 2


def test_e11_t01_c3_nothing_is_sent_after_a_no():
    w = world()
    w.env.answers[:] = ["n"]
    assert w.run(task(SEND, "mem", USE, ASK))[1] == ["B06"] and w.sent == []


# C5

def test_e11_t01_c5_a_library_of_the_task_brings_a_channel():
    w = World({"a.mem": ["who", "a@x"]}, {"letter": LETTER}, answers=["y"])
    assert w.run(task(SEND, "mem, letter", USE, ASK))[0] and w.sent == [("a@x", "Hello a@x")]
    assert World({"a.mem": ["who", "a@x"]}).codes(task(SEND, "mem", USE, ASK)) == ["K201"]


def test_e11_t01_c5_an_unknown_channel_names_the_known_ones():
    found = messages(world(), task(SEND.replace("letter", "pigeon"), "mem", "a.mem, Send pigeon", "Ask me before Send pigeon"))
    assert found == [(6, "K201", "'Send pigeon' is not a known step. The known ones: Send letter")]


@pytest.mark.parametrize("text, code", [
    ("Library l\nChannel Letter\n  to text\nNative send with post\n", "K107"),
    ("Library l\nChannel letter\n  to text\n", "'Native' line under 'Channel letter'"),
    ("Library l\nChannel letter\n  to text\nDo\n  Show\n", "K104"),
    ("Library l\nChannel letter\n  from column\nNative calculate with double, gives number\n", "Native send with <driver>"),
    ("Library l\nChannel letter\n  to column\nNative send with post\n", "K608")])
def test_e11_t01_c5_a_wrong_channel_definition_is_refused(text, code):
    _, found = parse_library(text.encode(), "l.lib")
    assert found and code in str(found[0])


def test_e11_t01_c5_send_and_a_channel_are_defined_once():
    own = {"l": "Library l\nStep Send\nDo\n  Show\n"}
    assert "K604" in world(own).codes(task("Open a.mem\nShow", "mem, l"))
    two = {"one": LETTER.replace("Library letter", "Library one"), "two": LETTER.replace("Library letter", "Library two")}
    assert "K604" in world(two).codes(task(SEND, "mem, one, two", USE, ASK))


def test_e11_t01_c5_a_hidden_second_definition_is_reported_and_does_not_crash():
    own = {"mine": LETTER.replace("Library letter", "Library mine"),
           "outer": "Library outer\n\nImport mine\n\nStep Remind\n  who column\nDo\n  Send letter every time\n    to who\n    body \"x\"\n"}
    text = task("Open a.mem\nRemind\n  who who\n" + SEND.split("\n", 1)[1], "mem, outer", USE, ASK)
    assert world(own).codes(text) == ["K604"]


def test_e11_t01_c5_the_core_does_not_name_e_mail():
    for path in (ROOT / "kostur").rglob("*.py"):
        assert not re.search("e-?mail|smtp", path.read_text("utf-8"), re.I), path.name
    assert "Channel  email" in (ROOT / "libs/smtp/smtp.lib").read_text("utf-8")
