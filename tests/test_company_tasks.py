"""E13-T05 and T06: the month end of the invented company, tasks that run one after the other on each other's files."""
import re
from collections import defaultdict

import pytest

from kostur import cli, env
from tests import test_samples
from tests.mailbox import open_mailbox
from tests.spec_tables import ROOT
from tests.test_samples import contents, copy_sample, expected_file
from tests.test_medium_samples import sheet
from tests.written import readable

FOLDERS = {"en": ROOT / "samples/en/company", "tr": ROOT / "samples/tr/şirket"}
FIRST_HALF = {"en": ["1-sales", "2-payments", "3-overdue"], "tr": ["1-satışlar", "2-ödemeler", "3-gecikenler"]}
SECOND_HALF = {"en": ["4-products", "5-targets", "6-month-report"], "tr": ["4-ürünler", "5-hedefler", "6-ay-raporu"]}
BRANCHES = {"en": "branches.xlsx", "tr": "şubeler.xlsx"}
REPORT = {"en": "month-report.xlsx", "tr": "ay-raporu.xlsx"}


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


def test_e13_t06_c1_the_last_three_run_after_the_first_and_give_their_kept_results(folder, lang, monkeypatch):
    open_mailbox(monkeypatch)
    run_in_order(folder, lang, FIRST_HALF[lang] + SECOND_HALF[lang])


def test_e13_t06_c2_each_has_30_to_80_lines_and_the_company_has_4_to_5_libraries(lang):
    for name in SECOND_HALF[lang]:
        assert 30 <= len((FOLDERS[lang] / f"{name}.task").read_text("utf-8").splitlines()) <= 80, name
    assert 4 <= len(list((FOLDERS[lang] / "lib").glob("*.lib"))) <= 5


def before_the_report(folder, lang):
    for name in FIRST_HALF[lang] + SECOND_HALF[lang][:2]:
        assert cli.main(["run", str(folder / f"{name}.task")]) == 0
    return str(folder / f"{SECOND_HALF[lang][2]}.task")


def test_e13_t06_c3_without_a_yes_no_manager_gets_the_report(folder, lang, monkeypatch):
    letters, report = open_mailbox(monkeypatch), before_the_report(folder, lang)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "n")
    assert cli.main(["run", report]) == 0
    assert letters == []


def test_e13_t06_c3_each_manager_gets_their_own_branch_once(folder, lang, monkeypatch):
    letters, report = open_mailbox(monkeypatch), before_the_report(folder, lang)
    assert letters == [] and cli.main(["run", report]) == 0
    managers = {mail: (branch, manager) for branch, manager, mail in sheet(folder / BRANCHES[lang])}
    assert len(letters) == 6 and {letter["to"] for letter in letters} == set(managers)
    branches = {branch for branch, _ in managers.values()}
    for letter in letters:
        branch, manager = managers[letter["to"]]
        assert manager in letter["body"] and branch in letter["subject"]
        assert [other for other in branches if other in letter["body"]] == [branch]
    assert len(sheet(folder / REPORT[lang])) == 6
    letters.clear()
    assert cli.main(["run", report]) == 0
    assert letters == []


def used_files(path):
    """{"input": [...], "output": [...]} from the Use lines of a task, a folder as `every .csv in sales`."""
    use = re.search(r"^Use +(.*?)\n\n", path.read_text("utf-8"), re.M | re.S)[1]
    found = defaultdict(list)
    for name, role in re.findall(r"([^,\s][^,]*?) as (input|output)", use):
        found[role].append(name)
    return found


def test_e13_t06_c4_the_readme_says_what_each_task_reads_and_writes(lang):
    text = (FOLDERS[lang] / "README.md").read_text("utf-8")
    rows = [[re.findall(r"`([^`]+)`", cell) for cell in line.split("|")[1:-1]] for line in text.splitlines() if re.match(r"\| `\d", line)]
    assert [row[0] for row in rows] == [[f"{name}.task"] for name in FIRST_HALF[lang] + SECOND_HALF[lang]]
    written = set()
    for (task,), _, reads, writes in rows:
        files = used_files(FOLDERS[lang] / task)
        assert reads == files["input"] and writes == files["output"], task
        assert all(name in written or (FOLDERS[lang] / name.split(" in ")[-1]).exists() for name in reads), task
        written.update(writes)


def test_e13_t06_c4_the_readme_says_who_uses_each_library(lang):
    text = (FOLDERS[lang] / "README.md").read_text("utf-8")
    told = {row[0]: set(row[1:]) for line in text.splitlines() if line.startswith("| `lib/") for row in [re.findall(r"`([^`]+)`", line)]}
    used = defaultdict(set)
    for path in [*FOLDERS[lang].glob("*.task"), *(FOLDERS[lang] / "lib").glob("*.lib")]:
        for library in imports(path):
            used[f"lib/{library}.lib"].add(path.relative_to(FOLDERS[lang]).as_posix())
    assert told == used and len(told) == 5
