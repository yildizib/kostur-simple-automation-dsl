"""E13-T02: the two tasks of medium size. Their numbers are also compared with a calculation of their own."""
import csv
import re
from collections import defaultdict
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

from kostur import cli, env
from tests import test_samples
from tests.spec_tables import ROOT

SETS = {"en": ("office", "branches", ",", "%m/%d/%Y", ".,"), "tr": ("ofis", "şubeler", ";", "%d.%m.%Y", ",.")}
REPORT = {"en": "branch-report.task", "tr": "şube-raporu.task"}
ORDER = {"en": "order-proposal.task", "tr": "sipariş-önerisi.task"}


def source(lang, name):
    return (ROOT / "samples" / lang / SETS[lang][0] / name).read_text("utf-8")


def ran(lang, name, tmp_path, monkeypatch):
    """The folder after the task was run on 31.12.2026."""
    monkeypatch.setattr(env, "date", test_samples.Day)
    monkeypatch.setattr(env.LocalEnvironment, "ask", lambda self, question: "y")
    folder = tmp_path / "work"
    test_samples.copy_sample(ROOT / "samples" / lang / SETS[lang][0], folder)
    assert cli.main(["run", str(folder / name)]) == 0
    return folder


def sheet(path):
    return [row for row in openpyxl.load_workbook(path).active.iter_rows(values_only=True)][1:]


def table(path, lang):
    return list(csv.reader(path.read_text("utf-8-sig").splitlines(), delimiter=SETS[lang][2]))[1:]


def number(text, lang):
    decimal, thousands = SETS[lang][4]
    return Decimal(text.replace(thousands, "").replace(decimal, ".") or "0")


def near(one, other):
    return abs(Decimal(str(one)) - Decimal(str(other))) < Decimal("0.000001")


def same_rows(found, wanted):
    assert len(found) == len(wanted)
    for row, expected in zip(found, wanted):
        for one, other in zip(row, expected, strict=True):
            one = one.date() if hasattr(one, "date") else one
            assert one == other if isinstance(other, (str, date)) else near(one, other), (row, expected)


@pytest.mark.parametrize("lang", SETS)
def test_e13_t02_c1_the_report_of_the_branches_is_what_a_separate_calculation_says(lang, tmp_path, monkeypatch):
    text = source(lang, REPORT[lang])
    for form in (r"^  Open +every \.csv in \S+, file name as \S+$", r"^  Keep +\S+ in last month$", r"^  Summarize by ",
                 r"^Import +(share|pay),"):
        assert re.search(form, text, re.M), form
    folder = ran(lang, REPORT[lang], tmp_path, monkeypatch)
    products = {row[0]: row[1:] for row in sheet(next(folder.glob("*r*ler.xlsx" if lang == "tr" else "products.xlsx")))}
    sales, groups = defaultdict(list), defaultdict(Decimal)
    for path in (folder / SETS[lang][1]).glob("*.csv"):
        for day, code, quantity, discount in table(path, lang):
            month, number_of_day = (int(day[:2]), int(day[3:5])) if lang == "en" else (int(day[3:5]), int(day[:2]))
            if month == 11:
                amount = Decimal(quantity) * Decimal(str(products[code][2])) - number(discount, lang)
                sales[path.stem].append((amount, date(2026, month, number_of_day)))
                groups[path.stem, products[code][1]] += amount
    totals = {branch: sum(amount for amount, _ in rows) for branch, rows in sales.items()}
    whole = sum(totals.values())
    assert len(totals) == 3 and len(groups) > 6
    wanted = [(branch, len(sales[branch]), total, total / len(sales[branch]), max(day for _, day in sales[branch]), total / whole * 100)
              for branch, total in sorted(totals.items(), key=lambda one: -one[1])]
    first, second = ("branch-report.xlsx", "best-groups.xlsx") if lang == "en" else ("şube-raporu.xlsx", "en-iyi-gruplar.xlsx")
    same_rows(sheet(folder / first), wanted)
    best = []
    for branch in sorted(totals):
        amount, group = max((amount, group) for (one, group), amount in groups.items() if one == branch)
        best.append((branch, group, amount, amount / totals[branch] * 100))
    same_rows(sheet(folder / second), best)


@pytest.mark.parametrize("lang", SETS)
def test_e13_t02_c2_the_proposal_is_what_a_separate_calculation_says(lang, tmp_path, monkeypatch):
    text = source(lang, ORDER[lang])
    for form in (r"^  Match +with \S+\.xlsx by ", r"^  Choose ", r"^  Fill ", r"^Import +(stock|stok),"):
        assert re.search(form, text, re.M), form
    assert re.search(r"^  \w+ +yes/no$", source(lang, "lib/stock.lib" if lang == "en" else "lib/stok.lib"), re.M)
    folder = ran(lang, ORDER[lang], tmp_path, monkeypatch)
    data, rules, listed, by_supplier = {
        "en": ("warehouse.csv", "order-rules.xlsx", "order-proposal.xlsx", "order-by-supplier.csv"),
        "tr": ("depo.csv", "sipariş-kuralları.xlsx", "sipariş-önerisi.xlsx", "tedarikçi-özeti.csv")}[lang]
    today, week, later = ("today", "this week", "can wait") if lang == "en" else ("bugün", "bu hafta", "bekleyebilir")
    rule = {row[0]: row[1:] for row in sheet(folder / rules)}
    wanted, suppliers = {}, defaultdict(list)
    for code, product, stock in table(folder / data, lang):
        stock, (supplier, minimum, target, price, sold) = int(stock or 0), rule[code]
        if stock < minimum and sold in ("yes", "evet"):
            cost = (target - stock) * Decimal(str(price))
            wanted[code] = (supplier, code, product, stock, target - stock, cost, today if stock == 0 else week if stock < 10 else later)
            suppliers[supplier].append(cost)
    found = sheet(folder / listed)
    assert {row[6] for row in found} == {today, week, later}
    same_rows(sorted(found, key=lambda row: row[1]), [wanted[code] for code in sorted(wanted)])
    summary = [(name, int(count), number(value, lang)) for name, count, value in table(folder / by_supplier, lang)]
    assert summary == sorted(((name, len(costs), sum(costs)) for name, costs in suppliers.items()), key=lambda one: -one[2])


@pytest.mark.parametrize("lang", SETS)
def test_e13_t02_c1_e13_t02_c2_the_results_are_kept(lang, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(env, "date", test_samples.Day)
    for number_of_task, name in enumerate((REPORT[lang], ORDER[lang])):
        folder = tmp_path / str(number_of_task)
        folder.mkdir()
        test_samples.test_sample(ROOT / "samples" / lang / SETS[lang][0] / name, folder, capsys, monkeypatch)


@pytest.mark.parametrize("lang", SETS)
def test_e13_t02_c3_both_tasks_have_30_to_40_lines(lang):
    for name in (REPORT[lang], ORDER[lang]):
        assert 30 <= len(source(lang, name).splitlines()) <= 40, name
