"""E08-T01, E08-T02: the messages of the program are English."""
import re

import pytest

from kostur.errors import SyntaxFault
from kostur.lines import read_lines
from tests.memory import World, task
from tests.spec_tables import ROOT

# every module of the core except the commands, which E08-T03 translates
FILES = sorted(path for path in (ROOT / "kostur").rglob("*.py") if path.name != "cli.py")
TURKISH_LETTER = re.compile("[çğıöşüÇĞİÖŞÜ]")
# data, not messages: the name of the product, the default words of Format, the Turkish alphabet of Sort
DATA = re.compile(r"Koştur|no: str = \"hayır\"|_FOLD = |_ALPHABET = |replace\(\"I\", \"ı\"\)")


def test_e08_t02_c3_no_turkish_letter_is_left_in_the_messages_of_the_core():
    assert {path.name for path in FILES} >= {"approval.py", "runner.py", "trace.py", "explain.py", "launchd.py", "sort.py"}
    found = [
        f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
        for path in FILES
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        if TURKISH_LETTER.search(line) and not DATA.search(line)
    ]
    assert not found, "\n".join(found)


BAD = [
    ("Open a.mem\nKeep sehr is Van", "K301"),
    ("Open a.mem\nTotal ad by sehir", "K303"),
    ("Open a.mem\nFrobnicate x", "K201"),
    ("Open a.mem\nSave as a.mem", "K"),
]


@pytest.mark.parametrize("source, code", BAD)
def test_e08_t01_c1_a_bad_task_is_refused_in_english_with_the_same_code(source, code):
    world = World({"a.mem": ["ad|sehir|tutar", "Ali|Van|5"]})
    errors = world.check(task(source, "mem", "a.mem")).report.errors
    assert errors and errors[0].code.startswith(code)
    text = str(errors[0])
    assert text.startswith("Line ") and not TURKISH_LETTER.search(text) and "satır" not in text.lower()


def test_e08_t01_c1_the_lines_of_a_file_that_is_not_utf8_are_refused_in_english():
    with pytest.raises(SyntaxFault) as error:
        read_lines(b"\xff\xfe\x00")
    assert not TURKISH_LETTER.search(error.value.message)


def test_e08_t01_c2_the_check_modules_are_among_the_scanned_files():
    names = {path.stem for path in FILES}
    assert names >= set("lines parser check bind expr calls steps values schema table library library_parser".split())
    assert "join" in names


STEPS = "Open a.mem\nPost once per ad\n  to adres\n  body ad"
ROWS = ["ad|adres", "Ali|ali@x"]


def ask_and_send(answers):
    world = World({"a.mem": ROWS}, answers=answers)
    return world, world.run(task(STEPS, "mem, post", "a.mem, Post", "Ask me before Post"))


def test_e08_t02_c1_the_question_before_sending_is_english_and_y_approves():
    world, (good, codes, _) = ask_and_send(["y"])
    assert good and codes == []
    question = world.env.asked[0]
    assert "[y/n]" in question and not TURKISH_LETTER.search(question) and "Onayl" not in question
    assert world.sent == [("ali@x", "Ali")]


@pytest.mark.parametrize("answer", ["e", "evet", "h", "", None])
def test_e08_t02_c1_only_y_or_yes_approves(answer):
    world, (good, codes, _) = ask_and_send([answer])
    assert codes == ["B06"] and not world.sent


def test_e08_t02_c1_a_missing_file_is_refused_in_english():
    world = World({})
    errors = world.check(task("Open a.mem", "mem", "a.mem")).report.errors
    assert errors and not TURKISH_LETTER.search(str(errors[0])) and "bulunamad" not in str(errors[0])


def test_e08_t02_c2_explain_describes_every_step_in_english():
    from kostur.explain import explain

    world = World({"a.mem": ROWS})
    compiled = world.check(task(STEPS, "mem, post", "a.mem, Post", "Ask me before Post"))
    assert compiled.ok, compiled.report.errors
    out = explain(compiled.program)
    assert "Steps:" in out and "You are asked first: Post" in out
    assert not TURKISH_LETTER.search(out), out
