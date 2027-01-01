"""E13-T05: the month end of the invented company, tasks that run one after the other on each other's files."""
import re

import pytest

from kostur import cli, env
from tests import test_samples
from tests.spec_tables import ROOT
from tests.test_samples import contents, copy_sample, expected_file
from tests.written import readable

FOLDERS = {"en": ROOT / "samples/en/company", "tr": ROOT / "samples/tr/şirket"}
FIRST_HALF = {"en": ["1-sales", "2-payments", "3-overdue"], "tr": ["1-satışlar", "2-ödemeler", "3-gecikenler"]}


@pytest.fixture(params=["en", "tr"])
def lang(request):
    return request.param


@pytest.fixture
def folder(lang, tmp_path, monkeypatch):
    """The company before its month end, on the first day of the new month."""
    monkeypatch.setattr(env, "date", test_samples.MonthEnd)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
    copy_sample(FOLDERS[lang], tmp_path / "company")
    return tmp_path / "company"


def run_in_order(folder, lang, names):
    """Runs them in one folder, and compares what each has written with its kept result."""
    for name in names:
        before = contents(folder)
        assert cli.main(["run", str(folder / f"{name}.task")]) == 0
        written = {path: data for path, data in contents(folder).items() if ".kostur" not in path.parts and before.get(path) != data}
        kept = expected_file(FOLDERS[lang] / f"{name}.task").read_text("utf-8")
        assert sorted(re.findall(r"^=== (\S+\.\w+)$", kept, re.M)) == sorted(path.as_posix() for path in written)
        for path in written:
            assert f"=== {path.as_posix()}\n{readable(folder / path)}" in kept


def imports(path):
    """The libraries of its own folder that a task or a library imports."""
    line = re.search(r"^Import +(.+)", path.read_text("utf-8"), re.M)
    own = {p.stem for p in (FOLDERS["en"] / "lib").glob("*.lib")} | {p.stem for p in (FOLDERS["tr"] / "lib").glob("*.lib")}
    return own & set(re.split(r", *", line[1])) if line else set()


def test_e13_t05_c1_the_tasks_run_in_their_order_and_give_their_kept_results(folder, lang):
    run_in_order(folder, lang, FIRST_HALF[lang])


def test_e13_t05_c2_each_has_30_to_80_lines_and_imports_a_library(lang):
    for name in FIRST_HALF[lang]:
        path = FOLDERS[lang] / f"{name}.task"
        assert 30 <= len(path.read_text("utf-8").splitlines()) <= 80 and imports(path), name


def test_e13_t05_c2_a_library_is_shared_and_one_calls_another(lang):
    used = [imports(FOLDERS[lang] / f"{name}.task") for name in FIRST_HALF[lang]]
    assert any(sum(library in task for task in used) >= 2 for library in set().union(*used))
    assert any(imports(path) for path in (FOLDERS[lang] / "lib").glob("*.lib"))


@pytest.mark.parametrize("command", ["check", "run"])
def test_e13_t05_c3_a_task_started_too_early_names_the_missing_file(command, folder, lang, capsys):
    before = contents(folder)
    assert cli.main([command, str(folder / f"{FIRST_HALF[lang][2]}.task")]) == 1
    told = capsys.readouterr()
    assert {"en": "invoice-state.csv", "tr": "fatura-durumu.csv"}[lang] + " was not found" in told.out + told.err
    assert contents(folder) == before
