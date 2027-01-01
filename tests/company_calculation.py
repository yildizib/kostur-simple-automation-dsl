"""The month end of the invented company, calculated a second time from its data, with nothing of Koştur.

`calculate` gives for every file of the six tasks the rows that it must have; `differences` compares them with a written file.
"""
import csv
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import Decimal

import openpyxl

LANGUAGES = {
    "en": {"delimiter": ",", "day": "%m/%d/%Y", "decimal": ".", "thousands": ",", "yes": "yes", "sales": "sales",
           "states": ("paid", "not paid", "a little short", "partly paid"), "steps": ("lawyer", "phone call", "e-mail"),
           "advice": ("sold at a loss", "check price", "keep"), "results": ("target reached", "close to it", "below target"),
           "input": ("products.xlsx", "customers.xlsx", "invoices.xlsx", "payments.csv", "targets.xlsx")},
    "tr": {"delimiter": ";", "day": "%d.%m.%Y", "decimal": ",", "thousands": ".", "yes": "evet", "sales": "satışlar",
           "states": ("ödendi", "ödenmedi", "biraz eksik", "kısmen ödendi"), "steps": ("avukat", "telefon", "e-posta"),
           "advice": ("zararına satılıyor", "fiyatına bak", "devam"), "results": ("hedefe ulaştı", "hedefe yakın", "hedefin altında"),
           "input": ("ürünler.xlsx", "müşteriler.xlsx", "faturalar.xlsx", "ödemeler.csv", "hedefler.xlsx")},
}
OUTPUT = {
    "en": ("month-sales.csv", "sales-by-branch.xlsx", "invoice-state.csv", "payment-check.xlsx", "overdue-customers.xlsx",
           "overdue-by-branch.csv", "product-profit.xlsx", "weak-products.xlsx", "group-profit.xlsx", "bonus.xlsx",
           "target-by-branch.csv", "month-report.xlsx"),
    "tr": ("ay-satışları.csv", "şubeye-göre-satış.xlsx", "fatura-durumu.csv", "ödeme-kontrolü.xlsx", "geciken-müşteriler.xlsx",
           "şubeye-göre-geciken.csv", "ürün-kârı.xlsx", "zayıf-ürünler.xlsx", "grup-kârı.xlsx", "primler.xlsx",
           "şubeye-göre-hedef.csv", "ay-raporu.xlsx"),
}
NEAR = Decimal("0.000001")


def rows_of(path, lang):
    """The rows of a file without its header, as they are written."""
    if path.suffix == ".xlsx":
        return list(openpyxl.load_workbook(path).active.iter_rows(min_row=2, values_only=True))
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.reader(file, delimiter=LANGUAGES[lang]["delimiter"]))[1:]


def number(cell, lang):
    if isinstance(cell, str):
        words = LANGUAGES[lang]
        cell = cell.replace(words["thousands"], "").replace(words["decimal"], ".")
    return Decimal(str(cell or 0))


def day(cell, lang):
    if isinstance(cell, str):
        return datetime.strptime(cell, LANGUAGES[lang]["day"]).date()
    return cell.date() if isinstance(cell, datetime) else cell


def grouped(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    return groups


def added(rows, place):
    return sum((row[place] for row in rows), Decimal(0))


def shares(rows, place):
    """Each row with the percent that its number at this place is of the whole."""
    whole = added(rows, place)
    return [(*row, row[place] / whole * 100) for row in rows]


def highest_first(rows, place):
    return sorted(rows, key=lambda row: -row[place])


def calculate(folder, lang, today):
    """{file name: rows} of everything that the month end writes on this day."""
    words = LANGUAGES[lang]
    products, customers, invoices, payments, targets = (rows_of(folder / name, lang) for name in words["input"])
    sold = sales_of_the_month(folder, lang, today, {row[0]: row[1:] for row in products})
    branches = grouped(sold, lambda row: row[0])
    by_branch = [(name, len(rows), added(rows, 9), added(rows, 10), added(rows, 9) / len(rows)) for name, rows in branches.items()]
    state, check = payments_and_invoices(invoices, payments, lang)
    late_customers, late_branches = overdue(state, customers, lang, today)
    bonus, reached = against_targets(sold, targets, lang)
    late = {row[0]: row[1:] for row in late_branches}
    report = [(name, len(branches[name]), added(branches[name], 10), *rest, *late.get(name, (0, 0)),
               rest[1] / added(sold, 9) * 100, words["results"][0 if rest[2] >= 100 else 1 if rest[2] >= 90 else 2])
              for name, *rest in reached]
    tables = (sold, highest_first(shares(by_branch, 2), 2), state, check, late_customers, late_branches,
              *product_tables(sold, lang), bonus, reached, highest_first(report, 4))
    return dict(zip(OUTPUT[lang], tables, strict=True))


def sales_of_the_month(folder, lang, today, products):
    last = today.replace(day=1) - timedelta(1)
    result = []
    for path in sorted((folder / LANGUAGES[lang]["sales"]).glob("*.csv")):
        for written, receipt, code, person, channel, quantity, discount, returned in rows_of(path, lang):
            on = day(written, lang)
            if (on.year, on.month) != (last.year, last.month) or returned == LANGUAGES[lang]["yes"]:
                continue
            name, group, price, cost = products[code]
            quantity = number(quantity, lang)
            net = quantity * number(price, lang) - number(discount, lang)
            result.append((path.stem, on, receipt, code, name, group, person or None, channel, quantity, net,
                           net - quantity * number(cost, lang)))
    return result


def payments_and_invoices(invoices, payments, lang):
    paid = grouped(payments, lambda row: row[1])
    states = LANGUAGES[lang]["states"]
    result = []
    for invoice, customer, written, due, amount in invoices:
        parts = paid.get(invoice, [])
        amount, received = number(amount, lang), sum((number(part[3], lang) for part in parts), Decimal(0))
        rest = amount - received
        state = states[0 if rest <= 0 else 1 if received == 0 else 2 if rest <= 3 else 3]
        latest = max((day(part[0], lang) for part in parts), default=None)
        result.append((invoice, customer, day(written, lang), day(due, lang), amount, received, latest, rest, state))
    check = [(state, len(rows), added(rows, 4), added(rows, 7)) for state, rows in grouped(result, lambda row: row[8]).items()]
    return result, highest_first(shares(check, 2), 2)


def overdue(state, customers, lang, today):
    _, not_paid, _, partly = LANGUAGES[lang]["states"]
    known = {row[0]: (row[1], row[2]) for row in customers}
    late = [(row[1], *known.get(row[1], (None, None)), row[7], (today - row[3]).days)
            for row in state if row[8] in (not_paid, partly) and row[3] < today]
    branches = {name: (len(rows), added(rows, 3)) for name, rows in grouped(late, lambda row: row[2]).items()}
    result = []
    for (code, name, branch), rows in grouped(late, lambda row: row[:3]).items():
        rest, longest = added(rows, 3), max(row[4] for row in rows)
        step = LANGUAGES[lang]["steps"][0 if longest > 90 and rest > 5000 else 1 if longest > 45 else 2]
        result.append((code, name, branch, len(rows), rest, longest, rest / branches[branch][1] * 100, step))
    return highest_first(result, 4), sorted((name, *rest) for name, rest in branches.items() if name)


def product_tables(sold, lang):
    words, result = LANGUAGES[lang]["advice"], []
    for key, rows in grouped(sold, lambda row: row[3:6]).items():
        sales, profit = added(rows, 9), added(rows, 10)
        margin = profit / sales * 100
        result.append((*key, added(rows, 8), sales, profit, margin, words[0 if profit < 0 else 1 if margin < 10 else 2]))
    weak = sorted(((*row[:3], *row[4:]) for row in result if row[7] != words[2]), key=lambda row: row[5])
    groups = [(name, len(rows), added(rows, 4), added(rows, 5)) for name, rows in grouped(result, lambda row: row[2]).items()]
    return highest_first(result, 5), weak, highest_first(shares(groups, 3), 3)


def against_targets(sold, targets, lang):
    people, bonus = grouped(sold, lambda row: row[6]), []
    for code, name, branch, target in targets:
        target, sales = number(target, lang), added(people.get(code, []), 9)
        reached = sales / target * 100
        rate = Decimal("0.03") if reached >= 120 else Decimal("0.02") if reached >= 100 else 0
        bonus.append((branch, name, target, sales, reached, target - sales, sales * rate))
    branches = []
    for branch, rows in sorted(grouped(bonus, lambda row: row[0]).items()):
        target, sales = added(rows, 2), added([row for row in sold if row[0] == branch], 9)
        branches.append((branch, target, sales, sales / target * 100, target - sales))
    return highest_first(bonus, 4), branches


def differences(path, wanted, lang):
    """What is not as it was calculated, one text for each cell; empty when the file is right."""
    found = rows_of(path, lang)
    if len(found) != len(wanted):
        return [f"{len(found)} rows instead of {len(wanted)}"]
    return [f"row {place}: {one!r} instead of {other!r}"
            for place, (row, right) in enumerate(zip(found, wanted, strict=True), 1)
            for one, other in zip(row, right, strict=True) if not same(one, other, lang)]


def same(cell, right, lang):
    if right is None or cell in (None, ""):
        return right is None and cell in (None, "")
    if isinstance(right, str):
        return cell == right
    if isinstance(right, date):
        return day(cell, lang) == right
    return abs(number(cell, lang) - right) < NEAR
