"""E13 and E13-T07: the samples of the size of real work, and the separate calculation of what the company writes."""
import csv
import re
import time

import openpyxl
import pytest

from kostur import cli, env
from tests import company_calculation as calculation
from tests import test_samples
from tests.mailbox import open_mailbox
from tests.spec_tables import ROOT
from tests.test_company_tasks import BRANCHES, FIRST_HALF, FOLDERS, SECOND_HALF, run_in_order

TODAY = test_samples.MonthEnd.today()
OFFICE = {"en": ["branch-report", "order-proposal", "weekly-follow-up"], "tr": ["şube-raporu", "sipariş-önerisi", "haftalik-takip"]}
COMPANY = {lang: FIRST_HALF[lang] + SECOND_HALF[lang] for lang in FOLDERS}
NEW_TASKS = [path for lang in FOLDERS for path in
             [ROOT / "samples" / lang / {"en": "office", "tr": "ofis"}[lang] / f"{name}.task" for name in OFFICE[lang]]
             + [FOLDERS[lang] / f"{name}.task" for name in COMPANY[lang]]]


@pytest.fixture(scope="module", params=["en", "tr"])
def closed(request, tmp_path_factory):
    """(language, folder, letters, seconds) after the six tasks have run one after the other on 1 January 2027."""
    lang, folder = request.param, tmp_path_factory.mktemp("month") / "company"
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(env, "date", test_samples.MonthEnd)
        patch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
        letters = open_mailbox(patch)
        test_samples.copy_sample(FOLDERS[lang], folder)
        start = time.perf_counter()
        assert [cli.main(["run", str(folder / f"{name}.task")]) for name in COMPANY[lang]] == [0] * 6
        return lang, folder, letters, time.perf_counter() - start


@pytest.fixture(scope="module")
def wanted(closed):
    lang, folder, *_ = closed
    return calculation.calculate(folder, lang, TODAY)


def test_e13_t07_c1_e13_c2_every_row_and_total_equals_the_separate_calculation(closed, wanted):
    lang, folder, *_ = closed
    tasks = " ".join((FOLDERS[lang] / f"{name}.task").read_text("utf-8") for name in COMPANY[lang])
    written = set(re.findall(r"(\S+) as output", tasks))
    assert set(wanted) == written and len(written) == 12
    assert {name: calculation.differences(folder / name, rows, lang) for name, rows in wanted.items()} == dict.fromkeys(wanted, [])


def test_e13_t07_c1_e13_c2_every_manager_reads_the_calculated_numbers(closed, wanted):
    lang, folder, letters, _ = closed
    mails = {row[0]: row[2] for row in calculation.rows_of(folder / BRANCHES[lang], lang)}
    bodies = {letter["to"]: letter["body"] for letter in letters}
    assert len(letters) == len(bodies) == 6
    for branch, _, profit, target, sales, _, _, invoices, late, *_ in wanted[calculation.OUTPUT[lang][-1]]:
        numbers = [calculation.number(text, lang) for text in re.findall(r"\d[\d.,]*\d|\d", bodies[mails[branch]])]
        assert sorted(numbers) == sorted([profit, target, sales, invoices, late])


def with_one_changed_number(path, target, place, lang):
    """A copy in which the number in this column of the last row is larger by 0.01."""
    if path.suffix == ".xlsx":
        book = openpyxl.load_workbook(path)
        cell = book.active.cell(book.active.max_row, place + 1)
        cell.value = float(cell.value or 0) + 0.01
        book.save(target)
        return
    words = calculation.LANGUAGES[lang]
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file, delimiter=words["delimiter"]))
    rows[-1][place] = str(calculation.number(rows[-1][place], lang) + calculation.Decimal("0.01")).replace(".", words["decimal"])
    with target.open("w", encoding="utf-8-sig", newline="") as file:
        csv.writer(file, delimiter=words["delimiter"]).writerows(rows)


def test_e13_t07_c1_a_changed_number_is_found_in_every_number_column(closed, wanted, tmp_path):
    lang, folder, *_ = closed
    for name, rows in wanted.items():
        places = [place for place, value in enumerate(rows[-1]) if isinstance(value, int | calculation.Decimal)]
        assert places, name
        for place in places:
            with_one_changed_number(folder / name, tmp_path / name, place, lang)
            assert len(calculation.differences(tmp_path / name, rows, lang)) == 1, (name, place)


def test_e13_t07_c1_a_missing_row_is_found(closed, wanted):
    lang, folder, *_ = closed
    for name, rows in wanted.items():
        assert calculation.differences(folder / name, rows[:-1], lang), name


def test_e13_t07_c1_the_calculation_uses_nothing_of_kostur():
    text = (ROOT / "tests" / "company_calculation.py").read_text("utf-8")
    assert set(re.findall(r"^(?:from|import) (\w+)", text, re.M)) == {"collections", "csv", "datetime", "decimal", "openpyxl"}


def test_e13_t07_c2_e13_c4_the_six_tasks_take_less_than_60_seconds(closed):
    lang, folder, _, seconds = closed
    sales = (folder / calculation.LANGUAGES[lang]["sales"]).glob("*.csv")
    assert sum(len(calculation.rows_of(path, lang)) for path in sales) >= 5000
    assert seconds < 60


DOCUMENTS = ["language/overview.md", "language/libraries.md", "language/examples.md", "skills/writing-kostur-tasks/SKILL.md",
             "release-notes/0.2.0.md"]


@pytest.mark.parametrize("name", DOCUMENTS)
def test_e13_t07_c3_the_documents_point_to_the_large_samples(name):
    text = (ROOT / "docs" / name).read_text("utf-8")
    assert "samples/en/company/" in text or "samples/en/office/" in text


def test_e13_t07_c3_a_task_of_the_company_is_an_example():
    blocks = re.findall(r"```task\n(.*?)```", (ROOT / "docs/language/examples.md").read_text("utf-8"), re.S)
    assert any((FOLDERS["en"] / f"{name}.task").read_text("utf-8") in blocks for name in COMPANY["en"])


def test_e13_t07_c4_the_findings_are_written_down_with_what_stands_there_instead():
    notes = (ROOT / "docs/SESSIONS.md").read_text("utf-8")
    part = re.search(r"^## [^\n]*what the large samples showed\n(.*?)(?=^## )", notes, re.M | re.S)[1]
    findings = re.findall(r"^\d+\. \*\*.*?(?=^\d+\. |\Z)", part, re.M | re.S)
    assert len(findings) >= 5 and all("Written instead: `" in finding for finding in findings)
    files = [path for path in (ROOT / "samples").rglob("*.*") if path.suffix in (".task", ".lib")]
    samples = " ".join(" ".join(path.read_text("utf-8").split()) for path in files)
    for finding in findings:
        line = re.search(r"Written instead: `([^`]+)`", finding)[1]
        assert " ".join(line.split()) in samples, line


@pytest.mark.parametrize("path", NEW_TASKS, ids=lambda path: path.stem)
def test_e13_c1_every_new_task_gives_its_kept_result(path, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(env, "date", test_samples.Day)
    test_samples.test_sample(path, tmp_path, capsys, monkeypatch)


@pytest.mark.parametrize("lang", FOLDERS)
def test_e13_c1_the_company_runs_one_task_after_the_other(lang, tmp_path, monkeypatch):
    monkeypatch.setattr(env, "date", test_samples.MonthEnd)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
    open_mailbox(monkeypatch)
    test_samples.copy_sample(FOLDERS[lang], tmp_path / "company")
    run_in_order(tmp_path / "company", lang, COMPANY[lang])


def test_e13_c3_no_task_is_too_long_and_each_imports_a_library_of_its_folder():
    assert len(NEW_TASKS) == 18
    for path in NEW_TASKS:
        text = path.read_text("utf-8")
        own = {library.stem for library in (path.parent / "lib").glob("*.lib")}
        assert len(text.splitlines()) <= 80 and own & set(re.search(r"^Import +(.+)", text, re.M)[1].split(", ")), path.name


@pytest.mark.parametrize("lang", FOLDERS)
def test_e13_c3_the_libraries_have_date_and_yes_no_parameters(lang):
    folders = {path.parent for path in NEW_TASKS if path.is_relative_to(ROOT / "samples" / lang)}
    text = "\n".join(path.read_text("utf-8") for folder in folders for path in (folder / "lib").glob("*.lib"))
    assert re.search(r"^  \w+ +date$", text, re.M) and re.search(r"^  \w+ +yes/no$", text, re.M)
