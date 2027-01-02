"""E13-T03: the large weekly follow-up. What it writes and sends is also compared with a calculation of its own."""
import re
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal

import pytest

from kostur import env
from tests import test_samples
from tests.mailbox import open_mailbox
from tests.spec_tables import ROOT
from tests.test_medium_samples import number, ran, same_rows, sheet, source, table

TODAY = date(2026, 12, 31)
TASK = {"en": "weekly-follow-up.task", "tr": "haftalik-takip.task"}
FILES = {"en": ("open-invoices.xlsx", "received.csv", "clients.xlsx", "late-list.xlsx", "by-representative.xlsx"),
         "tr": ("açık-faturalar.xlsx", "gelen-ödemeler.csv", "cariler.xlsx", "geciken-listesi.xlsx", "temsilciye-göre.xlsx")}
DEGREES = {"en": ("serious", "late", "new"), "tr": ("ciddi", "gecikmiş", "yeni")}


def late_invoices(folder, lang):
    """[(number, name, e-mail, representative, due, days late, open amount)], in the order of the file."""
    invoices, received, clients = FILES[lang][:3]
    paid = defaultdict(Decimal)
    for _, invoice, amount in table(folder / received, lang):
        paid[invoice] += number(amount, lang)
    people = {code: rest for code, *rest in sheet(folder / clients)}
    result = []
    for invoice, code, due, amount in sheet(folder / invoices):
        due = due.date() if isinstance(due, datetime) else due
        left = Decimal(str(amount)) - paid[invoice]
        if left > 0 and due < TODAY:
            name, mail, representative = people.get(code, (None, None, None))
            result.append((invoice, name, mail, representative, due, (TODAY - due).days, left))
    return result


def degree(days, lang):
    return DEGREES[lang][0 if days > 60 else 1 if days > 15 else 2]


def amount_in(text, lang):
    return number(re.search(r"[\d.,]*\d", text)[0], lang)


def follow(lang, tmp_path, monkeypatch, capsys):
    """(folder, letters, what the screen showed)"""
    letters = open_mailbox(monkeypatch)
    folder = ran(lang, TASK[lang], tmp_path, monkeypatch)
    return folder, letters, capsys.readouterr().out


@pytest.mark.parametrize("lang", TASK)
def test_e13_t03_c1_the_size_the_files_and_the_libraries(lang):
    text = source(lang, TASK[lang])
    assert 60 <= len(text.splitlines()) <= 80
    use = re.search(r"^Use .*?\n\n", text, re.M | re.S)[0]
    assert use.count("as input") >= 3
    libraries = [name for name in re.search(r"^Import +(.+)", text, re.M)[1].split(", ") if name not in ("en-us", "tr")]
    assert 2 <= len(libraries) <= 3
    assert all(source(lang, f"lib/{name}.lib") for name in libraries)
    assert any(re.search(r"^  \w+ +date$", source(lang, f"lib/{name}.lib"), re.M) for name in libraries)  # E13-T03-C2


@pytest.mark.parametrize("lang", TASK)
def test_e13_t03_c1_e13_t03_c2_the_result_is_kept(lang, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(env, "date", test_samples.Day)
    folder = "office" if lang == "en" else "ofis"
    test_samples.test_sample(ROOT / "samples" / lang / folder / TASK[lang], tmp_path, capsys, monkeypatch)


@pytest.mark.parametrize("lang", TASK)
def test_e13_t03_c2_the_lists_and_the_letters_are_what_a_separate_calculation_says(lang, tmp_path, monkeypatch, capsys):
    folder, letters, _ = follow(lang, tmp_path, monkeypatch, capsys)
    late = late_invoices(folder, lang)
    assert {degree(one[5], lang) for one in late} == set(DEGREES[lang])

    listed = sheet(folder / FILES[lang][3])
    days = [row[4] for row in listed]
    assert days == sorted(days, reverse=True)
    wanted = {one[0]: (one[0], one[1], one[3], one[4], one[5], degree(one[5], lang), one[6]) for one in late}
    assert len(listed) == len(wanted)
    for row in listed:
        expected = wanted[row[0]]
        assert row[1:3] == expected[1:3]
        same_rows([row[3:]], [expected[3:]])

    groups = defaultdict(list)
    for one in late:
        groups[one[3]].append(one)
    summary = [(name, len(rows), sum(one[6] for one in rows), max(one[5] for one in rows)) for name, rows in groups.items()]
    found = {row[0]: row[1:] for row in sheet(folder / FILES[lang][4])}
    assert set(found) == {name for name, *_ in summary}
    for name, *numbers in summary:
        same_rows([found[name]], [numbers])

    customers = defaultdict(list)
    for one in late:
        if one[5] > 15 and one[2]:
            customers[one[2]].append(one)
    assert {letter["to"] for letter in letters} == set(customers) and len(letters) == len(customers) > 5
    for letter in letters:
        rows = customers[letter["to"]]
        whole, oldest = sum(one[6] for one in rows), max(one[5] for one in rows)
        assert amount_in(letter["subject"], lang) == whole
        assert rows[0][1] in letter["body"] and rows[0][3] in letter["body"]
        assert f" {len(rows)}" in letter["body"] and f" {oldest} " in letter["body"]


@pytest.mark.parametrize("lang", TASK)
def test_e13_t03_c2_without_a_yes_nothing_is_sent(lang, tmp_path, monkeypatch, capsys):
    letters = open_mailbox(monkeypatch)
    folder = tmp_path / "work"
    test_samples.copy_sample(ROOT / "samples" / lang / ("office" if lang == "en" else "ofis"), folder)
    monkeypatch.setattr(env, "date", test_samples.Day)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "n")
    assert test_samples.cli.main(["run", str(folder / TASK[lang])]) == 0
    assert letters == [] and not (folder / ".kostur" / "sent.json").exists()


@pytest.mark.parametrize("lang, unknown, no_address", [
    ("en", "No match in clients.xlsx for 1 of 23 rows: C77", "'E-mail' is empty, skipped (open-invoices.xlsx row "),
    ("tr", "No match in cariler.xlsx for 1 of 23 rows: C77", "'E-posta' is empty, skipped (açık-faturalar.xlsx row "),
])
def test_e13_t03_c3_the_screen_warns_of_an_unknown_customer_and_an_empty_address(
        lang, unknown, no_address, tmp_path, monkeypatch, capsys):
    *_, screen = follow(lang, tmp_path, monkeypatch, capsys)
    warnings = screen[screen.index("Look at this first:"):screen.index("Who is included:")]
    assert unknown in warnings and no_address in warnings
