"""Every sample runs, and gives exactly the result kept in `tests/expected/`.

After an intended change: KOSTUR_UPDATE=1 .venv/bin/pytest tests/test_samples.py, then read the diff.
"""
import os
import re
import shutil
from datetime import date

import pytest

from kostur import cli, env
from kostur.effects import listing
from kostur.verbs import CORE_VERBS
from kostur_libs import LIBRARIES
from tests.mailbox import open_mailbox
from tests.spec_tables import ROOT
from tests.written import readable

SAMPLES = ROOT / "samples"
TASKS = sorted(SAMPLES.rglob("*.task"))  # both sets: samples/en and samples/tr
EXPECTED = ROOT / "tests" / "expected"
UPDATE = os.environ.get("KOSTUR_UPDATE") == "1"


def expected_file(path):
    return EXPECTED / path.relative_to(SAMPLES).with_suffix(".txt")


class Day(date):
    @classmethod
    def today(cls):
        return date(2026, 12, 31)


class MonthEnd(date):
    """The first day after the data of the company, so that last month is the December of its sales."""
    @classmethod
    def today(cls):
        return date(2027, 1, 1)


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(env, "date", Day)


def copy_sample(source, folder):
    """Without what an earlier run by hand left there, and without a real email.toml: a test must never send e-mail."""
    steps = "\n".join(task.read_text("utf-8") for task in source.glob("*.task"))
    written = re.findall(r"^ *(?:Save|Draft email) +as +(\S+)", steps, re.M)
    shutil.copytree(source, folder, ignore=shutil.ignore_patterns("email.toml", ".kostur", *written))


def earlier(path):
    """The tasks that must have run before this one: in a folder with numbered tasks, those with a smaller number."""
    number = re.match(r"\d+-", path.name)
    return [p for p in sorted(path.parent.glob("*.task")) if number and p.name < path.name]


WRITTEN_BEFORE = {}  # the files that the earlier tasks of a folder wrote; each of them runs only once in a test session


def run_earlier(path, folder):
    """Puts into the folder what the tasks before this one write; they run one after the other on each other's files."""
    for task in earlier(path):
        if task not in WRITTEN_BEFORE:
            start = contents(folder)
            assert cli.main(["run", str(folder / task.name)]) == 0
            WRITTEN_BEFORE[task] = {name: data for name, data in contents(folder).items() if start.get(name) != data}
        for name, data in WRITTEN_BEFORE[task].items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)


def contents(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file() and p.name != "lock"}


@pytest.mark.parametrize("path", TASKS, ids=lambda p: str(p.relative_to(SAMPLES)))
def test_sample(path, tmp_path, capsys, monkeypatch):
    folder = tmp_path / "is"
    copy_sample(path.parent, folder)
    if re.match(r"\d+-", path.name):
        monkeypatch.setattr(env, "date", MonthEnd)
    with monkeypatch.context() as patch:
        patch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
        run_earlier(path, folder)
    capsys.readouterr()
    before, result = contents(folder), []
    for command in ("check", "explain", "try"):
        assert cli.main([command, str(folder / path.name)]) == 0
        found = capsys.readouterr()
        assert not found.err and "[U0" not in found.out
        result.append(f"=== {command}\n{found.out}")
    assert contents(folder) == before
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
    if "Send email" in path.read_text("utf-8"):  # without settings it must stop before doing anything
        assert cli.main(["run", str(folder / path.name)]) == 1
        assert "email.toml" in capsys.readouterr().err and contents(folder) == before
    letters = open_mailbox(monkeypatch)
    assert cli.main(["run", str(folder / path.name)]) == 0
    ran = capsys.readouterr()
    result.append(f"=== run\n{ran.out}{ran.err}")
    if letters:
        result.append("=== sent\n" + "\n".join(listing(letters)))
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
    assert cli.main(["check", str(path)]) == 0


def test_readme_lists_every_sample():
    text = (SAMPLES / "README.md").read_text("utf-8")
    assert [p.name for p in TASKS if p.name not in text] == []


def test_masked_samples_do_not_leak(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "is"
    copy_sample(SAMPLES / "en" / "privacy", folder)
    cli.main(["run", str(folder / "hide-phone.task")])
    assert "05321234567" not in (folder / "shared.csv").read_text("utf-8-sig")
    assert "0532***4567" in (folder / "shared.csv").read_text("utf-8-sig")


def test_e02_t03_c2_examples_document_matches_the_samples():
    text = (ROOT / "docs/language/examples.md").read_text("utf-8")
    shipped = {p.read_text("utf-8") for p in SAMPLES.rglob("*.*") if p.suffix in (".task", ".lib")}
    blocks = re.findall(r"```(?:task|lib)\n(.*?)```", text, re.S)
    assert blocks and all(block in shipped for block in blocks)


def test_samples_use_the_whole_language():
    """A new verb or standard library needs a sample, otherwise this file says nothing about it."""
    text = "\n".join(p.read_text("utf-8") for p in SAMPLES.rglob("*.*") if p.suffix in (".task", ".lib"))
    imported = set(re.findall(r"[\w-]+", " ".join(re.findall(r"^Import +(.+)", text, re.M))))
    assert [verb for verb in CORE_VERBS if not re.search(rf"^ +{verb}\b", text, re.M)] == []
    assert sorted(set(LIBRARIES.names()) - imported) == ["csv", "excel", "smtp"]  # never imported
    assert ".csv" in text and ".xlsx" in text
