"""E08-T06: the samples, their data and their kept results are English."""
import hashlib
import re

import openpyxl

from tests.spec_tables import ROOT, as_before_e14

# T11 moved the English set to `en/`; the fingerprints were renewed then, because its numbers and e-mail addresses changed.
SAMPLES = ROOT / "samples" / "en"
EXPECTED = ROOT / "tests" / "expected" / "en"
FOLDERS = {"basics", "company", "email", "report", "library", "office", "privacy", "region", "orders"}
OLD_FOLDERS = {"temel", "eposta", "rapor", "kutuphane", "gizlilik", "bolge", "siparis"}
TURKISH_LETTERS = re.compile("[çğışöüÇĞİŞÖÜ]")
OLD_WORDS = re.compile(
    r"\b(faturalar|musteriler|tahsilat|gecikme|geciken|durum|acil|stok|borc|azalan|kalem|liste|gizle|rapor|"
    r"sipari[sş]|temsilci|paylasim|arama|telefon|maskeli|aciliyet|hatirlatma|gonderim|haftalik|ozet)\b",
    re.I,
)
# A fingerprint (in any order) of the numbers and e-mail addresses that the kept results of the English set have.
NUMBERS_OF_RESULTS = {
    "region/us-orders": "e4771573949a424f",
    "email/real-sending": "10d860c1cec76d1a",
    "email/weekly-collection": "84d65c43b01f5ad5",
    "email/reminder": "37c4de5aca5cdf2a",
    "email/item-list": "8c3b8fafb225fae0",
    "privacy/masked-list": "1a02de4dc5c322f7",
    "privacy/hide-phone": "3361d2f444fa596f",
    "library/very-late": "81928bd48630f6e2",
    "library/summary-list": "b808699fc14ecec5",
    "report/urgency": "f62a49ed84d4002b",
    "report/representative-report": "10012d3675302a30",
    "basics/low-stock": "6242e41c6dd0d06d",
    "basics/debt-report": "d11b647c482085a4",
    "basics/payment-status": "ca35644c9f3c6900",
    "basics/stock-value": "94ae013a258f5e5a",
}


def sample_files():
    return [p for p in SAMPLES.rglob("*") if p.is_file() and ".kostur" not in p.parts]


def test_e08_t06_c1_folders_and_files_have_english_names():
    folders = {p.name for p in SAMPLES.iterdir() if p.is_dir()} | {p.name for p in EXPECTED.iterdir() if p.is_dir()}
    assert folders <= FOLDERS, folders - FOLDERS
    assert not folders & OLD_FOLDERS
    names = [p.relative_to(ROOT).as_posix() for p in sample_files() + list(EXPECTED.rglob("*.txt"))]
    assert names
    for name in names:
        assert not TURKISH_LETTERS.search(name) and not OLD_WORDS.search(name), name
    assert {p.parent.name for p in SAMPLES.rglob("*.task")} <= FOLDERS


def header_cells(path):
    if path.suffix == ".xlsx":
        sheet = openpyxl.load_workbook(path).active
        return [str(c) for row in list(sheet.iter_rows(values_only=True))[:3] for c in row if c is not None]
    return path.read_text("utf-8").splitlines()[0].split(";" if ";" in path.read_text("utf-8").splitlines()[0] else ",")


def test_e08_t06_c2_tasks_column_names_and_comments_are_english():
    tasks = list(SAMPLES.rglob("*.task")) + list(SAMPLES.rglob("*.lib"))
    assert len(tasks) >= 18
    for path in tasks:
        text = path.read_text("utf-8")
        assert not TURKISH_LETTERS.search(text), path.name
        assert not OLD_WORDS.search(text), path.name
    data = [p for p in sample_files() if p.suffix in (".xlsx", ".csv")]
    assert len(data) >= 10
    for path in data:
        for cell in header_cells(path):
            assert not TURKISH_LETTERS.search(cell) and not OLD_WORDS.search(cell), (path.name, cell)


def test_e08_t06_c3_results_keep_their_numbers_and_drafts():
    kept = {p.relative_to(EXPECTED).with_suffix("").as_posix() for p in EXPECTED.rglob("*.txt")}
    assert set(NUMBERS_OF_RESULTS) <= kept  # samples may be added later
    for name, fingerprint in NUMBERS_OF_RESULTS.items():
        text = as_before_e14((EXPECTED / f"{name}.txt").read_text("utf-8"))
        tokens = sorted(re.findall(r"\d+(?:[.,]\d+)*|[\w.]+@[\w.]+", text))
        assert hashlib.sha256(" ".join(tokens).encode()).hexdigest()[:16] == fingerprint, name
