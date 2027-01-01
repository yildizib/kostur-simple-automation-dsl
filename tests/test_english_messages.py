"""E08-T01: the messages of the check phase are English."""
import re

import pytest

from kostur.errors import SyntaxFault
from kostur.lines import read_lines
from tests.memory import World, task
from tests.spec_tables import ROOT

CHECK_MODULES = "lines parser check bind expr calls steps values schema table library library_parser evaluate errors".split()
FILES = [ROOT / "kostur" / f"{name}.py" for name in CHECK_MODULES] + sorted((ROOT / "kostur" / "verbs").glob("*.py"))
TURKISH_LETTER = re.compile("[çğıöşüÇĞİÖŞÜ]")
# data, not messages: the name of the product, the default words of Format, the Turkish alphabet of Sort
DATA = re.compile(r"Koştur|no: str = \"hayır\"|_FOLD = |_ALPHABET = |replace\(\"I\", \"ı\"\)")


def test_e08_t01_c2_no_turkish_letter_is_left_in_the_messages_of_the_check_phase():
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
