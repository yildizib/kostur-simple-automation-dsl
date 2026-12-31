"""Every example in the documentation must parse."""
import re

import pytest

from kostur.parser import parse_library, parse_task
from tests.spec_tables import ROOT

BLOCK = re.compile(r"^```(task|lib)\n(.*?)^```$", re.M | re.S)
FOUND = [pytest.param(kind, text, id=f"{path.name}-{number}")
         for path in sorted((ROOT / "docs").rglob("*.md")) if "brainstorm" not in path.parts
         for number, (kind, text) in enumerate(BLOCK.findall(path.read_text(encoding="utf-8")))]


@pytest.mark.parametrize("kind, text", FOUND)
def test_example_parses(kind, text):
    if kind == "task":
        _, found = parse_task(text)
    else:
        name = re.search(r"^Library (\S+)", text, re.M)[1]
        _, found = parse_library(text, f"{name}.lib")
    assert [str(d) for d in found] == []


def test_there_are_examples():
    assert len(FOUND) > 10
