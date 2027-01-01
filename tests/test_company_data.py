"""E13-T04: the data of the invented company, which `samples/make_company.py` writes."""
import csv
import importlib.util
import re
from collections import Counter, defaultdict
from decimal import Decimal

import openpyxl
import pytest

from tests.spec_tables import ROOT

SAMPLES = ROOT / "samples"
SETS = {"en": "en/company", "tr": "tr/şirket"}
TURKISH = re.compile(r"[çğışöüÇĞİŞÖÜ]|\b(?i:evet|hayır|hayir|ise)\b")


def load():
    spec = importlib.util.spec_from_file_location("make_company", SAMPLES / "make_company.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MAKER = load()


def cells(path):
    if path.suffix == ".xlsx":
        return [list(row) for row in openpyxl.load_workbook(path).active.iter_rows(values_only=True)]
    text = path.read_text("utf-8-sig")
    return list(csv.reader(text.splitlines(), delimiter=";" if ";" in text.splitlines()[0] else ","))


def data(folder):
    """{path: rows with the header}; what the tasks write, and the folders of Koştur, are not data."""
    paths = [folder / MAKER.NAMES[table][lang].format(name) for lang in (0, 1) if folder.name == MAKER.FOLDERS[lang].split("/")[1]
             for table in MAKER.NAMES for name in ([pair[lang] for pair in MAKER.BRANCHES] if table == "sales" else [""])]
    return {path.relative_to(folder).as_posix(): cells(path) for path in paths}


@pytest.fixture(scope="module", params=SETS)
def files(request):
    lang = request.param
    found = data(SAMPLES / SETS[lang])
    number = 0 if lang == "en" else 1
    begins = {table: pattern[number].split("{}")[0] for table, pattern in MAKER.NAMES.items()}  # "sales/" for all its branches
    return {table: [row for name, rows in found.items() if name.startswith(begin) for row in rows[1:]] for table, begin in begins.items()}


def money(text, files):
    point = "," if any(re.search(r",\d\d$", row[3]) for row in files["payments"]) else "."
    return Decimal(text.replace("." if point == "," else ",", "").replace(point, "."))


@pytest.mark.parametrize("lang", SETS)
def test_e13_t04_c1_the_script_writes_the_same_contents_as_the_files_in_git(lang, tmp_path):
    MAKER.write_all(tmp_path)
    written, kept = data(tmp_path / SETS[lang]), data(SAMPLES / SETS[lang])
    assert len(kept) == 12 and written == kept
    for name in kept:  # the csv files are equal to the last byte
        if name.endswith(".csv"):
            assert (tmp_path / SETS[lang] / name).read_bytes() == (SAMPLES / SETS[lang] / name).read_bytes()


def test_e13_t04_c1_the_script_uses_nothing_of_kostur_and_both_sets_have_the_same_numbers():
    assert "import kostur" not in (source := (SAMPLES / "make_company.py").read_text("utf-8")) and "from kostur" not in source
    english, turkish = (data(SAMPLES / SETS[lang]) for lang in SETS)
    assert [len(rows) for rows in english.values()] == [len(rows) for rows in turkish.values()]
    assert [row[4] for row in english["invoices.xlsx"][1:]] == [row[4] for row in turkish["faturalar.xlsx"][1:]]


def test_e13_t04_c2_the_sales_have_5000_to_10000_rows(files):
    assert 5000 <= len(files["sales"]) <= 10000


def test_e13_t04_c3_there_are_empty_cells(files):
    sellers, discounts = (sum(row[place] == "" for row in files["sales"]) for place in (3, 6))
    assert sellers > 20 and discounts > 1000
    assert sum(row[3] is None for row in files["customers"]) > 3


def test_e13_t04_c3_words_are_written_in_different_ways(files):
    channels = {row[4] for row in files["sales"]}
    assert len(channels) == 4
    spellings, customer = defaultdict(set), {row[0]: row[1] for row in files["invoices"]}
    for _, invoice, payer, _ in files["payments"]:
        spellings[customer[invoice]].add(payer)
    assert sum(len(names) == 2 for names in spellings.values()) > 50


def test_e13_t04_c3_there_are_equal_amounts(files):
    assert sum(count > 20 for count in Counter(row[4] for row in files["invoices"]).values()) >= 3


def test_e13_t04_c3_payments_fall_short_and_a_customer_is_unknown(files):
    paid = defaultdict(Decimal)
    for _, invoice, _, amount in files["payments"]:
        paid[invoice] += money(amount, files)
    missing = {row[0]: Decimal(str(row[4])) - paid[row[0]] for row in files["invoices"] if row[0] in paid}
    assert sum(0 < one <= 3 for one in missing.values()) > 20
    assert sum(one > 3 for one in missing.values()) > 50
    assert min(missing.values()) == 0
    known = {row[0] for row in files["customers"]}
    assert 0 < sum(row[1] not in known for row in files["invoices"]) < 10


def test_e13_t04_c4_every_address_ends_in_example_com(files):
    addresses = [str(cell) for rows in files.values() for row in rows for cell in row if cell and "@" in str(cell)]
    assert len(addresses) > 200 and len(set(addresses)) == len(addresses)
    assert all(re.fullmatch(r"[a-z.]+@example\.com", one) for one in addresses), [one for one in addresses if not one.isascii()]


def test_e13_t04_c4_the_english_set_has_no_turkish_word():
    for name, rows in data(SAMPLES / SETS["en"]).items():
        assert not TURKISH.search(name)
        assert [cell for row in rows for cell in row if TURKISH.search(str(cell))] == []
