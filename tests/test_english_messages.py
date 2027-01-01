"""E08-T01, E08-T02: the messages of the program are English."""
import re
from pathlib import Path

import pytest

from kostur.errors import SyntaxFault
from kostur.lines import read_lines
from tests.memory import World, task
from tests.spec_tables import ROOT

# every module of the core, the commands included
FILES = sorted(path for path in (ROOT / "kostur").rglob("*.py"))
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
    ("Open a.mem\nTotal ad by sehir as t", "K303"),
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
    assert "[y/n/list]" in question and not TURKISH_LETTER.search(question) and "Onayl" not in question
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
    out = explain(compiled.program, world.env.today())
    assert "Steps:" in out and "You are asked first: Post" in out
    assert not TURKISH_LETTER.search(out), out


# E08-T03: the commands

COMMANDS = ["check", "explain", "try", "debug", "run", "prepare", "approve", "columns"]
OLD_COMMANDS = ["kontrol", "acikla", "dene", "calistir", "hazirla", "onayla", "sutunlar", "bekleyenler", "zamanla"]


def test_e08_t03_c1_kostur_knows_the_english_commands_and_options(capsys):
    from kostur.cli import _parser
    parser = _parser()
    for command in COMMANDS:
        assert parser.parse_args([command, "a.task"]).path.name == "a.task"
    assert parser.parse_args(["pending"]).path == Path(".")
    assert parser.parse_args(["prepare", "--notify", "a.task"]).notify is True
    assert parser.parse_args(["debug", "--watch", "Van", "a.task"]).watch == "Van"
    assert parser.parse_args(["columns", "--format", "en-us", "a.task"]).format == "en-us"
    assert parser.parse_args(["schedule", "--list"]).list is True
    assert parser.parse_args(["schedule", "--remove", "a.task"]).remove is True


@pytest.mark.parametrize("old", OLD_COMMANDS)
def test_e08_t03_c2_an_old_command_ends_like_any_unknown_command(old, capsys):
    from kostur.cli import _parser

    def refusal(command):
        with pytest.raises(SystemExit) as stop:
            _parser().parse_args([command, "a.task"])
        return stop.value.code, capsys.readouterr().err

    code, text = refusal(old)
    other_code, other_text = refusal("frobnicate")
    assert code == other_code == 2
    assert text.replace(old, "X") == other_text.replace("frobnicate", "X")
    assert "did you mean" not in text.lower()


def test_e08_t03_c3_the_help_is_english(capsys):
    from kostur.cli import _parser
    parser = _parser()
    pages = [parser.format_help()]
    for action in parser._subparsers._group_actions:
        pages += [sub.format_help() for sub in action.choices.values()]
    assert len(pages) == 11
    text = "\n".join(pages)
    assert not TURKISH_LETTER.search(text)
    assert "<command>" in text and "<file>" in text and "--notify" in text and "--watch" in text
