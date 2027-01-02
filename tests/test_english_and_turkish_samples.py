"""E08-T11: the samples come in two complete sets: `samples/en/` is English in everything, `samples/tr/` is Turkish in everything."""
import re
from datetime import date

import openpyxl
import pytest

from kostur import cli, env
from kostur.verbs import CORE_VERBS
from kostur_libs import LIBRARIES
from tests import test_samples
from tests.spec_tables import ROOT

SAMPLES = ROOT / "samples"
EN, TR = SAMPLES / "en", SAMPLES / "tr"
EXPECTED = ROOT / "tests" / "expected"
TURKISH_LETTERS = re.compile("[çğışöüÇĞİŞÖÜ]")
TURKISH_WORDS = re.compile(r"\b(evet|hayır|hayir|ise)\b", re.I)
EN_FOLDERS = {"basics", "company", "email", "library", "office", "privacy", "region", "report"}
# What the English set calls each file, and what the Turkish set calls it. Some names carry Turkish letters and some do not, on purpose.
TR_NAMES = {
    "basics/debt-report.task": "temel/borç-raporu.task",
    "basics/low-stock.task": "temel/az-stok.task",
    "basics/payment-status.task": "temel/ödeme-durumu.task",
    "basics/stock-value.task": "temel/stok-değeri.task",
    "basics/invoices.xlsx": "temel/faturalar.xlsx",
    "basics/stock.csv": "temel/stok.csv",
    "company/1-sales.task": "şirket/1-satışlar.task",
    "company/2-payments.task": "şirket/2-ödemeler.task",
    "company/3-overdue.task": "şirket/3-gecikenler.task",
    "company/4-products.task": "şirket/4-ürünler.task",
    "company/5-targets.task": "şirket/5-hedefler.task",
    "company/6-month-report.task": "şirket/6-ay-raporu.task",
    "company/lib/target.lib": "şirket/lib/hedef.lib",
    "company/lib/balance.lib": "şirket/lib/bakiye.lib",
    "company/lib/closing.lib": "şirket/lib/kapanis.lib",
    "company/lib/sales.lib": "şirket/lib/satis.lib",
    "company/lib/share.lib": "şirket/lib/pay.lib",
    "company/branches.xlsx": "şirket/şubeler.xlsx",
    "company/customers.xlsx": "şirket/müşteriler.xlsx",
    "company/invoices.xlsx": "şirket/faturalar.xlsx",
    "company/payments.csv": "şirket/ödemeler.csv",
    "company/products.xlsx": "şirket/ürünler.xlsx",
    "company/sales/austin.csv": "şirket/satışlar/adana.csv",
    "company/sales/boston.csv": "şirket/satışlar/ankara.csv",
    "company/sales/chicago.csv": "şirket/satışlar/antalya.csv",
    "company/sales/denver.csv": "şirket/satışlar/bursa.csv",
    "company/sales/portland.csv": "şirket/satışlar/izmir.csv",
    "company/sales/seattle.csv": "şirket/satışlar/trabzon.csv",
    "company/targets.xlsx": "şirket/hedefler.xlsx",
    "email/customers.xlsx": "eposta/müşteriler.xlsx",
    "email/invoices.xlsx": "eposta/faturalar.xlsx",
    "email/email.toml.example": "eposta/email.toml.example",
    "email/item-list.task": "eposta/kalem-listesi.task",
    "email/open-total.task": "eposta/açık-toplam.task",
    "email/real-sending.task": "eposta/gerçek-gönderim.task",
    "email/reminder.task": "eposta/hatırlatma.task",
    "email/team-report.task": "eposta/ekip-raporu.task",
    "email/weekly-collection.task": "eposta/haftalik-tahsilat.task",
    "library/invoices.xlsx": "kütüphane/faturalar.xlsx",
    "library/lib/collection.lib": "kütüphane/lib/tahsilat.lib",
    "library/lib/report.lib": "kütüphane/lib/rapor.lib",
    "library/lib/share.lib": "kütüphane/lib/pay.lib",
    "library/sales-shares.task": "kütüphane/satış-payları.task",
    "library/sales.csv": "kütüphane/satışlar.csv",
    "library/summary-list.task": "kütüphane/özet-liste.task",
    "library/very-late.task": "kütüphane/çok-geciken.task",
    "office/branch-report.task": "ofis/şube-raporu.task",
    "office/branches/boston.csv": "ofis/şubeler/izmir.csv",
    "office/branches/denver.csv": "ofis/şubeler/ankara.csv",
    "office/branches/seattle.csv": "ofis/şubeler/bursa.csv",
    "office/lib/share.lib": "ofis/lib/pay.lib",
    "office/lib/stock.lib": "ofis/lib/stok.lib",
    "office/order-proposal.task": "ofis/sipariş-önerisi.task",
    "office/order-rules.xlsx": "ofis/sipariş-kuralları.xlsx",
    "office/products.xlsx": "ofis/ürünler.xlsx",
    "office/warehouse.csv": "ofis/depo.csv",
    "office/clients.xlsx": "ofis/cariler.xlsx",
    "office/lib/balance.lib": "ofis/lib/bakiye.lib",
    "office/lib/delay.lib": "ofis/lib/gecikme.lib",
    "office/open-invoices.xlsx": "ofis/açık-faturalar.xlsx",
    "office/received.csv": "ofis/gelen-ödemeler.csv",
    "office/weekly-follow-up.task": "ofis/haftalik-takip.task",
    "privacy/call-list.csv": "gizlilik/arama-listesi.csv",
    "privacy/customers.xlsx": "gizlilik/müşteriler.xlsx",
    "privacy/hide-phone.task": "gizlilik/telefon-gizle.task",
    "privacy/lib/hide.lib": "gizlilik/lib/gizle.lib",
    "privacy/masked-list.task": "gizlilik/maskeli-liste.task",
    "region/orders.csv": "bölge/siparişler.csv",
    "region/us-orders.task": "bölge/odenmemis-siparisler.task",
    "report/branch-totals.task": "rapor/şube-toplamları.task",
    "report/branches/boston.csv": "rapor/şubeler/izmir.csv",
    "report/branches/denver.xlsx": "rapor/şubeler/ankara.xlsx",
    "report/call-first.task": "rapor/önce-aranacaklar.task",
    "report/customers.xlsx": "rapor/müşteriler.xlsx",
    "report/invoices.xlsx": "rapor/faturalar.xlsx",
    "report/largest-and-last.task": "rapor/en-büyük-ve-son.task",
    "report/averages.task": "rapor/ortalamalar.task",
    "report/customer-summary.task": "rapor/müşteri-özeti.task",
    "report/late-this-month.task": "rapor/ay-sonu-gecikenler.task",
    "report/last-month.task": "rapor/geçen-ay.task",
    "report/monthly-sales.task": "rapor/aylık-satışlar.task",
    "report/months/2026-10.xlsx": "rapor/aylar/2026-10.xlsx",
    "report/months/2026-11.xlsx": "rapor/aylar/2026-11.xlsx",
    "report/months/2026-12.xlsx": "rapor/aylar/2026-12.xlsx",
    "report/payments.csv": "rapor/ödemeler.csv",
    "report/reminder-dates.task": "rapor/hatırlatma-günleri.task",
    "report/recent-sales.task": "rapor/son-satışlar.task",
    "report/record-sales.task": "rapor/rekor-satışlar.task",
    "report/sales-by-year.task": "rapor/yıllara-göre-satışlar.task",
    "report/sales.csv": "rapor/satışlar.csv",
    "report/representative-report.task": "rapor/temsilci-raporu.task",
    "report/underpaid.task": "rapor/eksik-ödenenler.task",
    "report/urgency.task": "rapor/aciliyet.task",
}
EN_COLUMNS = {
    "Invoice No", "Customer Code", "Amount", "Due Date", "Paid", "Customer", "E-mail", "Representative",
    "Product Code", "Product", "Stock", "Unit Price", "Name", "Phone", "Note", "Order", "Date",
}


def files(root):
    return sorted(p for p in root.rglob("*") if p.is_file() and ".kostur" not in p.parts and p.name != "README.md")


def relative(root):
    return {p.relative_to(root).as_posix() for p in files(root)}


def texts(path):
    """Everything a person can read in a file: the text, or every cell of a workbook."""
    if path.suffix == ".xlsx":
        sheet = openpyxl.load_workbook(path).active
        return [str(c) for row in sheet.iter_rows(values_only=True) for c in row if c is not None]
    return path.read_text("utf-8-sig").splitlines()


def headers(path):
    if path.suffix == ".xlsx":
        return [str(c) for row in list(openpyxl.load_workbook(path).active.iter_rows(values_only=True))[:3] for c in row if c is not None]
    line = path.read_text("utf-8-sig").splitlines()[0]
    return line.split(";" if ";" in line else ",")


def test_e08_t11_c1_samples_hold_only_a_readme_and_the_two_sets():
    assert {p.name for p in SAMPLES.iterdir()} == {"README.md", "make_company.py", "en", "tr"}
    assert {p.name for p in EN.iterdir()} == EN_FOLDERS
    assert (SAMPLES / "README.md").exists()
    assert {p.name for p in EXPECTED.iterdir() if p.is_dir()} == {"en", "tr"}
    assert {p.name for p in (EXPECTED / "en").iterdir()} == EN_FOLDERS
    assert {p.name for p in (EXPECTED / "tr").iterdir()} == {name.split("/")[0] for name in TR_NAMES.values() if name.endswith(".task")}


def test_e08_t11_c2_nothing_in_the_english_set_is_turkish():
    assert relative(EN) == set(TR_NAMES)
    kept = [p for p in (EXPECTED / "en").rglob("*.txt")]
    assert len(kept) == 40
    for path in files(EN) + kept:
        assert not TURKISH_LETTERS.search(path.relative_to(ROOT).as_posix()), path
        for text in texts(path):
            assert not TURKISH_LETTERS.search(text) and not TURKISH_WORDS.search(text), (path.name, text)


def test_e08_t11_c3_the_turkish_set_mirrors_the_english_set_in_turkish():
    assert relative(TR) == set(TR_NAMES.values())
    names = [p.name for p in files(TR) if p.suffix == ".task"]
    assert len(names) == 40
    assert any(TURKISH_LETTERS.search(name) for name in names) and any(not TURKISH_LETTERS.search(name) for name in names)
    data = [p for p in files(TR) if p.suffix in (".xlsx", ".csv")]
    for path in data:
        assert not set(headers(path)) & EN_COLUMNS, path.name
    assert any(TURKISH_LETTERS.search(cell) for path in data for cell in headers(path))
    assert any("hayır" in texts(path) for path in data)
    for path in files(TR):
        if path.suffix in (".task", ".lib"):
            text = path.read_text("utf-8")
            assert not set(re.findall(r"[{]([^}]+)[}]", text)) & EN_COLUMNS, path.name


def test_e08_t11_c3_the_two_sets_show_the_same_things():
    def shape(root):
        return sorted(re.sub(r"\s+", " ", line.split(maxsplit=1)[0]) for p in files(root) if p.suffix in (".task", ".lib")
                      for line in p.read_text("utf-8").splitlines() if re.match(rf"^ *({'|'.join(CORE_VERBS)}) {{2,}}", line))
    verbs_en, verbs_tr = shape(EN), shape(TR)
    assert len(verbs_en) == len(verbs_tr) and verbs_en == verbs_tr


def test_e08_t11_c4_every_task_of_both_sets_keeps_its_result():
    tasks = sorted(test_samples.TASKS)
    assert set(tasks) == {p for p in files(EN) + files(TR) if p.suffix == ".task"}
    assert len(tasks) == 80
    for path in tasks:
        kept = test_samples.expected_file(path)
        assert kept.exists() and kept.is_relative_to(EXPECTED / path.relative_to(SAMPLES).parts[0]), path
        assert "=== run" in kept.read_text("utf-8")
        assert not (path.parent / "email.toml").exists()


def test_e08_t11_c5_en_sets_write_the_american_format_and_tr_sets_the_turkish_one():
    def imported(path):
        return set(re.findall(r"[\w-]+", " ".join(re.findall(r"^Import +(.+)", path.read_text("utf-8"), re.M))))
    for path in files(EN):
        if path.suffix == ".task":
            assert "en-us" in imported(path) and "tr" not in imported(path), path.name
    region = next(p for p in files(TR) if p.name == "odenmemis-siparisler.task")
    assert "tr" in imported(region) and "en-us" not in imported(region)
    assert not any("en-us" in imported(p) for p in files(TR) if p.suffix in (".task", ".lib"))
    everything = "\n".join(p.read_text("utf-8") for p in files(EN) + files(TR) if p.suffix in (".task", ".lib"))
    used = set(re.findall(r"[\w-]+", " ".join(re.findall(r"^Import +(.+)", everything, re.M))))
    assert [verb for verb in CORE_VERBS if not re.search(rf"^ +{verb}\b", everything, re.M)] == []
    assert sorted(set(LIBRARIES.names()) - used) == ["csv", "excel", "smtp"]  # never imported


class Day(date):
    @classmethod
    def today(cls):
        return date(2026, 12, 31)


@pytest.mark.parametrize("name", ["report/urgency.task", "rapor/aciliyet.task"])
def test_e08_t11_c6_explain_tells_a_choose_case_with_then(name, monkeypatch, capsys, tmp_path):
    monkeypatch.setattr(env, "date", Day)
    folder = tmp_path / "is"
    test_samples.copy_sample((EN if "/" in name and name.startswith("report") else TR) / name.split("/")[0], folder)
    assert cli.main(["explain", str(folder / name.split("/")[1])]) == 0
    out = capsys.readouterr().out
    assert " then " in out and not re.search(r"\bise\b", out)
