"""Writes the data of the invented company of the samples, in English and in Turkish.

    .venv/bin/python samples/make_company.py             writes into samples/en/company and samples/tr/şirket
    .venv/bin/python samples/make_company.py <folder>    writes the same two sets into another folder

The seed is fixed, so the files always have the same contents. Nobody in them exists; every address ends in example.com.
"""

import csv
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import openpyxl

SEED, FIRST, LAST = 2026, date(2026, 10, 1), date(2026, 12, 31)
RECEIPTS, INVOICES, CUSTOMERS = 1250, 1400, 240  # receipts: about so many lines for each branch

BRANCHES = [
    ("austin", "adana"),
    ("boston", "ankara"),
    ("chicago", "antalya"),
    ("denver", "bursa"),
    ("portland", "izmir"),
    ("seattle", "trabzon"),
]
MANAGERS = [
    ("Avery Stone", "Ayça Taş"),
    ("Blake Rivers", "Barış Irmak"),
    ("Casey Field", "Cemre Tarla"),
    ("Drew Marsh", "Doğa Sazlık"),
    ("Emery Banks", "Evren Kıyı"),
    ("Finley Woods", "Fidan Orman"),
]
FIRST_NAMES = [
    ("Alex", "Ada"),
    ("Charlie", "Can"),
    ("Jamie", "Deniz"),
    ("Jordan", "Ege"),
    ("Kelly", "İpek"),
    ("Logan", "Kaya"),
    ("Morgan", "Lale"),
    ("Parker", "Mert"),
    ("Quinn", "Nil"),
    ("Riley", "Onur"),
    ("Sam", "Su"),
    ("Taylor", "Umut"),
]
LAST_NAMES = [("Hill", "Tepe"), ("Brook", "Dere"), ("Ash", "Çınar"), ("Frost", "Kır")]
SHOPS = [
    ("Alder", "Akasya"),
    ("Birch", "Badem"),
    ("Cedar", "Ceviz"),
    ("Daisy", "Çiğdem"),
    ("Elm", "Defne"),
    ("Fern", "Erguvan"),
    ("Ginger", "Fulya"),
    ("Hazel", "Gül"),
    ("Iris", "Ihlamur"),
    ("Juniper", "Kiraz"),
    ("Lilac", "Leylak"),
    ("Maple", "Manolya"),
    ("Nettle", "Nergis"),
    ("Olive", "Papatya"),
    ("Poppy", "Sümbül"),
]
TRADES = [
    ("Bakery", "Fırın"),
    ("Hotel", "Otel"),
    ("Clinic", "Klinik"),
    ("School", "Okul"),
    ("Cafe", "Kafe"),
    ("Studio", "Stüdyo"),
    ("Garden", "Bahçe"),
    ("Print", "Matbaa"),
]
PLACES = [("North", "Kuzey"), ("South", "Güney")]
GROUPS = [
    ("Paper", "Kâğıt", 3, 14),
    ("Writing", "Yazı", 1, 11),
    ("Desk", "Masaüstü", 6, 45),
    ("Furniture", "Mobilya", 60, 420),
    ("Lighting", "Aydınlatma", 18, 120),
    ("Storage", "Saklama", 9, 75),
]
KINDS = [
    ("Basic", "Temel"),
    ("Classic", "Klasik"),
    ("Compact", "Küçük"),
    ("Large", "Büyük"),
    ("Plus", "Artı"),
    ("Office", "Ofis"),
    ("Home", "Ev"),
    ("Travel", "Yol"),
]
CHANNELS = [("store", "mağaza"), ("online", "internet")]
RATES = [(0, 0.55), (0.05, 0.25), (0.1, 0.2)]

HEADS = {
    "sales": (
        ["Date", "Receipt No", "Product Code", "Rep Code", "Channel", "Quantity", "Discount", "Returned"],
        ["Tarih", "Fiş No", "Ürün Kodu", "Temsilci Kodu", "Kanal", "Adet", "İndirim", "İade"],
    ),
    "products": (
        ["Product Code", "Product", "Group", "Unit Price", "Purchase Price"],
        ["Ürün Kodu", "Ürün", "Grup", "Birim Fiyat", "Alış Fiyatı"],
    ),
    "customers": (["Customer Code", "Customer", "Branch", "E-mail"], ["Cari Kodu", "Müşteri", "Şube", "E-posta"]),
    "invoices": (
        ["Invoice No", "Customer Code", "Invoice Date", "Due Date", "Amount"],
        ["Fatura No", "Cari Kodu", "Fatura Tarihi", "Vade", "Tutar"],
    ),
    "payments": (["Payment Date", "Invoice No", "Payer", "Received"], ["Ödeme Tarihi", "Fatura No", "Ödeyen", "Gelen"]),
    "targets": (["Rep Code", "Representative", "Branch", "Target"], ["Temsilci Kodu", "Temsilci", "Şube", "Hedef"]),
    "branches": (["Branch", "Manager", "E-mail"], ["Şube", "Müdür", "E-posta"]),
}
NAMES = {
    "sales": ("sales/{}.csv", "satışlar/{}.csv"),
    "products": ("products.xlsx", "ürünler.xlsx"),
    "customers": ("customers.xlsx", "müşteriler.xlsx"),
    "invoices": ("invoices.xlsx", "faturalar.xlsx"),
    "payments": ("payments.csv", "ödemeler.csv"),
    "targets": ("targets.xlsx", "hedefler.xlsx"),
    "branches": ("branches.xlsx", "şubeler.xlsx"),
}
FOLDERS = ("en/company", "tr/şirket")
ASCII = str.maketrans("çğıöşüâÇĞİÖŞÜ", "cgiosuacgiosu")


class Chance(random.Random):
    """Only `random()` is used, whose numbers are the same in every version of Python."""

    def upto(self, low, high):
        return low + int(self.random() * (high - low + 1))

    def one(self, things):
        return things[self.upto(0, len(things) - 1)]

    def happens(self, share):
        return self.random() < share

    def weighted(self, pairs):
        left = self.random()
        for thing, share in pairs:
            left -= share
            if left < 0:
                return thing
        return pairs[-1][0]


def both(pair):
    return {"both": pair}


def address(names):
    return both([name.lower().replace("i̇", "i").translate(ASCII).replace(" ", ".") + "@example.com" for name in names])


def joined(*pairs):
    return [" ".join(pair[lang] for pair in pairs) for lang in (0, 1)]


def spelled(chance, pair, share):
    """Now and then somebody writes a name in capitals or without them."""
    if not chance.happens(share):
        return both(pair)
    return both([name.replace("i", "İ").upper() if lang else name.upper() for lang, name in enumerate(pair)])


def company():
    """{table: rows}; a cell is a value, or a pair of an English and a Turkish text."""
    chance = Chance(SEED)
    products = []
    for number in range(48):
        group, kind = GROUPS[number % 6], KINDS[number // 6]
        price = chance.upto(group[2] * 100, group[3] * 100) / 100
        products.append(
            [f"P{number + 1:03}", both(joined(group, kind)), both(group[:2]), price, round(price * chance.upto(52, 97) / 100, 2)]
        )
    people = [(first, last) for last in LAST_NAMES for first in FIRST_NAMES][:30]
    targets = [
        [f"R{number + 1:02}", both(joined(*name)), both(BRANCHES[number // 5]), float(chance.upto(9, 18) * 1000)]
        for number, name in enumerate(people)
    ]
    branches = [[both(branch), both(manager), address(manager)] for branch, manager in zip(BRANCHES, MANAGERS, strict=True)]

    names = [(shop, trade, place) for place in PLACES for trade in TRADES for shop in SHOPS][:CUSTOMERS]
    customers = []
    for number, name in enumerate(names):
        full = joined(*name)
        customers.append([f"C{number + 1:04}", both(full), both(chance.one(BRANCHES)), None if chance.happens(0.04) else address(full)])

    days = (LAST - FIRST).days
    sales = {}
    for number, branch in enumerate(BRANCHES):
        rows = []
        for _ in range(RECEIPTS + chance.upto(-200, 200)):
            product = chance.one(products)
            quantity = chance.upto(1, 3) if product[3] > 50 else chance.upto(1, 12)
            rate = chance.weighted(RATES)
            rows.append(
                [
                    FIRST + timedelta(chance.upto(0, days)),
                    product[0],
                    None if chance.happens(0.01) else f"R{number * 5 + chance.upto(1, 5):02}",
                    spelled(chance, chance.one(CHANNELS), 0.1),
                    quantity,
                    round(product[3] * quantity * rate, 2) if rate else None,
                    chance.happens(0.03),
                ]
            )
        rows.sort(key=lambda row: row[0])
        sales[branch] = [[row[0], f"{branch[0][0].upper()}-{place + 1:05}", *row[1:]] for place, row in enumerate(rows)]

    invoices, payments = [], []
    for number in range(INVOICES):
        customer = chance.one(customers)
        written = FIRST - timedelta(60) + timedelta(chance.upto(0, days + 60))
        due = written + timedelta(chance.one([15, 30, 45]))
        amount = (
            float(chance.one([250, 480, 1200])) if chance.happens(0.2) else chance.upto(4000, 480000) / 100
        )  # a service at a fixed price
        invoice = f"2026-{number + 1:05}"
        code = "C9999" if chance.happens(0.003) else customer[0]
        invoices.append([invoice, code, written, due, amount])
        part = chance.weighted([("whole", 0.62), ("short", 0.06), ("two", 0.12), ("half", 0.06), ("none", 0.14)])
        received = {
            "whole": [amount],
            "short": [round(amount - chance.upto(1, 300) / 100, 2)],
            "two": [round(amount * 0.4, 2)],
            "half": [round(amount * 0.5, 2)],
            "none": [],
        }[part]
        if part == "two":
            received.append(round(amount - received[0], 2))
        day = written
        for one in received:
            day += timedelta(chance.upto(3, 40))
            if day <= LAST:
                payments.append([day, invoice, spelled(chance, customer[1]["both"], 0.15), one])
    payments.sort(key=lambda row: (row[0], row[1]))
    return {
        "sales": sales,
        "products": products,
        "customers": customers,
        "invoices": invoices,
        "payments": payments,
        "targets": targets,
        "branches": branches,
    }


def in_language(value, lang):
    return value["both"][lang] if isinstance(value, dict) else value


def as_text(value, lang):
    """A cell of a csv file, as a program of that country writes it."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return (("no", "yes"), ("hayır", "evet"))[lang][value]
    if isinstance(value, date):
        return value.strftime(("%m/%d/%Y", "%d.%m.%Y")[lang])
    if isinstance(value, float):
        return f"{value:,.2f}".translate(str.maketrans(",.", ".,")) if lang else f"{value:,.2f}"
    return str(value)


def write(path, head, rows, lang):
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [[in_language(value, lang) for value in row] for row in rows]
    if path.suffix == ".csv":
        with path.open("w", encoding=("utf-8", "utf-8-sig")[lang], newline="") as file:
            csv.writer(file, delimiter=",;"[lang], lineterminator="\n").writerows(
                [head, *([as_text(value, lang) for value in row] for row in rows)]
            )
        return
    book = openpyxl.Workbook()
    for row in [head, *rows]:
        book.active.append(row)
    book.save(path)


def write_all(root):
    tables = company()
    for lang, folder in enumerate(FOLDERS):
        for table, rows in tables.items():
            parts = {branch[lang]: one for branch, one in rows.items()} if table == "sales" else {"": rows}
            for name, one in parts.items():
                write(Path(root) / folder / NAMES[table][lang].format(name), HEADS[table][lang], one, lang)


if __name__ == "__main__":
    write_all(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent)
