"""Every sample runs, and gives exactly the result kept in `tests/expected/`.

After an intended change: KOSTUR_UPDATE=1 .venv/bin/pytest tests/test_samples.py, then read the diff.
"""
import os
import re
import shutil
from datetime import date

import openpyxl
import pytest

from kostur import cli, env
from kostur.verbs import CORE_VERBS
from kostur_libs import LIBRARIES
from tests.spec_tables import ROOT

SAMPLES = ROOT / "samples"
TASKS = sorted(SAMPLES.rglob("*.task"))
EXPECTED = ROOT / "tests" / "expected"
UPDATE = os.environ.get("KOSTUR_UPDATE") == "1"


def expected_file(path):
    return EXPECTED / path.relative_to(SAMPLES).with_suffix(".txt")


def readable(path):
    """A written file as text, so that a difference can be read."""
    if path.suffix != ".xlsx":
        return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    lines = []
    for sheet in openpyxl.load_workbook(path):
        lines.append(f"[{sheet.title}]")
        lines += [" | ".join(f"{c.value!r} ({c.number_format})" for c in row) for row in sheet.iter_rows()]
    return "\n".join(lines) + "\n"


class Day(date):
    @classmethod
    def today(cls):
        return date(2026, 12, 31)


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(env, "date", Day)


def copy_sample(source, folder):
    """Without what an earlier run by hand left there, and without a real eposta.toml: a test must never send e-mail."""
    written = {name for task in source.glob("*.task") for name in re.findall(r"^ *Save +as +(\S+)", task.read_text("utf-8"), re.M)}
    shutil.copytree(source, folder, ignore=shutil.ignore_patterns("eposta.toml", ".kostur", "giden.csv", *written))


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file() and p.name != "kilit"}


@pytest.mark.parametrize("path", TASKS, ids=lambda p: str(p.relative_to(SAMPLES)))
def test_sample(path, tmp_path, capsys, monkeypatch):
    folder = tmp_path / "is"
    copy_sample(path.parent, folder)
    before, result = contents(folder), []
    for command in ("kontrol", "acikla", "dene"):
        assert cli.main([command, str(folder / path.name)]) == 0
        found = capsys.readouterr()
        assert not found.err and "[U0" not in found.out
        result.append(f"=== {command}\n{found.out}")
    assert contents(folder) == before
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "e")
    really_sends = "smtp" in path.read_text("utf-8")  # without settings it must stop before doing anything
    assert cli.main(["calistir", str(folder / path.name)]) == (1 if really_sends else 0)
    ran = capsys.readouterr()
    if really_sends:
        assert "eposta.toml" in ran.err and contents(folder) == before
    result.append(f"=== calistir\n{ran.out}{ran.err}")
    for name, data in sorted(contents(folder).items()):
        if ".kostur" not in name.parts and before.get(name) != data:
            result.append(f"=== {name.as_posix()}\n{readable(folder / name)}")
    result, kept = "\n".join(result), expected_file(path)
    if UPDATE:
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_text(result, "utf-8")
    assert kept.exists(), f"{kept.name} yok; KOSTUR_UPDATE=1 ile oluşturup okuyun"
    assert result == kept.read_text("utf-8")


def test_no_expected_result_without_a_sample():
    assert set(EXPECTED.rglob("*.txt")) == {expected_file(p) for p in TASKS}


@pytest.mark.parametrize("path", sorted(SAMPLES.rglob("*.lib")), ids=lambda p: p.name)
def test_sample_library(path):
    assert cli.main(["kontrol", str(path)]) == 0


def test_readme_lists_every_sample():
    text = (SAMPLES / "README.md").read_text("utf-8")
    assert [p.name for p in TASKS if p.name not in text] == []


def test_masked_samples_do_not_leak(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "is"
    copy_sample(SAMPLES / "gizlilik", folder)
    cli.main(["calistir", str(folder / "telefon-gizle.task")])
    assert "05321234567" not in (folder / "paylasim.csv").read_text("utf-8-sig")
    assert "0532***4567" in (folder / "paylasim.csv").read_text("utf-8-sig")


def test_examples_document_matches_the_samples():
    text = (ROOT / "docs/dil/ornekler.md").read_text("utf-8")
    shipped = {p.read_text("utf-8") for p in SAMPLES.rglob("*.*") if p.suffix in (".task", ".lib")}
    blocks = re.findall(r"```(?:task|lib)\n(.*?)```", text, re.S)
    assert blocks and all(block in shipped for block in blocks)


def test_samples_use_the_whole_language():
    """A new verb or standard library needs a sample, otherwise this file says nothing about it."""
    text = "\n".join(p.read_text("utf-8") for p in SAMPLES.rglob("*.*") if p.suffix in (".task", ".lib"))
    imported = set(re.findall(r"[\w-]+", " ".join(re.findall(r"^Import +(.+)", text, re.M))))
    assert [verb for verb in CORE_VERBS if not re.search(rf"^ +{verb}\b", text, re.M)] == []
    assert sorted(set(LIBRARIES.names()) - imported) == []
