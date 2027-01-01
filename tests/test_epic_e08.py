"""E08-T08: a test for each criterion of epic E08, and the release note of 0.2.0."""
import pytest

from kostur.cli import _parser
from kostur_libs.email import driver as outbox
from kostur_libs.smtp import driver as smtp
from tests import (
    test_english_document_names as documents,
    test_english_libraries as libraries,
    test_english_messages as messages,
    test_english_sample_names as samples,
)
from tests.spec_tables import ROOT

NOTE = ROOT / "docs" / "release-notes" / "0.2.0.md"
COMMANDS = ("check", "explain", "try", "debug", "run", "prepare", "approve", "columns", "pending")
# every old name of 0.1.0 with its new name
RENAMED = {
    "kostur kontrol": "kostur check", "kostur acikla": "kostur explain", "kostur dene": "kostur try", "kostur calistir": "kostur run",
    "kostur hazirla": "kostur prepare", "kostur onayla": "kostur approve", "kostur sutunlar": "kostur columns",
    "kostur bekleyenler": "kostur pending", "kostur zamanla": "kostur schedule", "--bildir": "--notify", "--izle": "--watch",
    "--kaldir": "--remove", "--liste": "--list",
    "eposta.toml": "email.toml", "sunucu": "server", "guvenlik": "security", "kullanici": "user", "gonderen": "sender",
    "KOSTUR_SMTP_SIFRE": "KOSTUR_SMTP_PASSWORD", "giden.csv": "outbox.csv", "tarih;adres;konu;metin": "date;to;subject;body",
    "KOSTUR_BASLIK": "KOSTUR_TITLE", "KOSTUR_ZAMAN": "KOSTUR_WHEN",
    ".kostur/kilit": ".kostur/lock", ".kostur/gonderilen.json": ".kostur/sent.json", ".kostur/bekleyen/": ".kostur/pending/",
    ".kostur/zamanlayici.log": ".kostur/scheduler.log",
    "maskeleme": "masking",
    "docs/dil/": "docs/language/", "fiiller.md": "verbs.md", "hatalar.md": "errors.md", "kutuphaneler.md": "libraries.md",
    "ornekler.md": "examples.md", "tanim.md": "overview.md", "spec_tr.md": "the English `spec.md` is the only spec",
    "samples/temel/": "samples/en/basics/", "samples/eposta/": "samples/en/email/", "samples/rapor/": "samples/en/report/",
    "samples/kutuphane/": "samples/en/library/", "samples/gizlilik/": "samples/en/privacy/", "samples/bolge/": "samples/en/region/",
    "eposta.toml.ornek": "email.toml.example", "faturalar.xlsx": "invoices.xlsx", "musteriler.xlsx": "customers.xlsx",
    "stok.csv": "stock.csv", "arama-listesi.csv": "call-list.csv", "borc-raporu.task": "debt-report.task",
    "azalan-stok.task": "low-stock.task", "odeme-durumu.task": "payment-status.task", "stok-degeri.task": "stock-value.task",
    "hatirlatma.task": "reminder.task", "haftalik-tahsilat.task": "weekly-collection.task",
    "gercek-gonderim.task": "real-sending.task", "temsilci-raporu.task": "representative-report.task",
    "aciliyet.task": "urgency.task", "cok-gecikenler.task": "very-late.task", "ozet-liste.task": "summary-list.task",
    "maskeli-liste.task": "masked-list.task", "telefon-gizle.task": "hide-phone.task", "abd-siparisleri.task": "us-orders.task",
    "lib/tahsilat.lib": "lib/collection.lib", "lib/rapor.lib": "lib/report.lib", "lib/gizle.lib": "lib/hide.lib",
}


def test_e08_c1_the_program_prints_no_turkish():
    messages.test_e08_t02_c3_no_turkish_letter_is_left_in_the_messages_of_the_core()
    libraries.test_e08_t05_c2_no_turkish_letter_is_left_in_the_drivers_and_the_library_files()
    libraries.test_e08_t05_c3_the_scan_of_the_messages_covers_libs()


@pytest.mark.parametrize("old", ["kontrol", "acikla", "dene", "calistir", "hazirla", "onayla", "sutunlar", "bekleyenler", "zamanla"])
def test_e08_c2_an_old_command_is_refused_like_any_unknown_command(old, capsys):
    with pytest.raises(SystemExit) as stop:
        _parser().parse_args([old, "a.task"])
    text = capsys.readouterr().err
    assert stop.value.code == 2 and "did you mean" not in text.lower()


def test_e08_c2_the_commands_are_english():
    commands = _parser()._subparsers._group_actions[0].choices
    assert set(COMMANDS) <= set(commands)


def test_e08_c3_the_settings_keep_the_new_names_only():
    assert smtp.SETTINGS == "email.toml" and smtp.PASSWORD == "KOSTUR_SMTP_PASSWORD" and outbox.FILE == "outbox.csv"
    assert set(smtp._TYPES) == {"server", "port", "security", "user", "sender"}


def test_e08_c4_every_file_and_directory_has_an_english_name():
    documents.test_e08_t07_c1_the_language_documents_have_english_names()
    documents.test_e08_t07_c3_no_file_or_directory_has_a_turkish_name()
    assert not (ROOT / "docs" / "dil").exists() and not (ROOT / "samples" / "eposta").exists()


def test_e08_c5_every_sample_is_english_and_keeps_its_result():
    samples.test_e08_t06_c1_folders_and_files_have_english_names()
    samples.test_e08_t06_c2_tasks_column_names_and_comments_are_english()
    samples.test_e08_t06_c3_results_keep_their_numbers_and_drafts()
    assert "excel, masking" in (ROOT / "samples" / "en" / "privacy" / "masked-list.task").read_text("utf-8")


def test_e08_c6_the_release_note_names_every_old_name_and_its_new_name():
    text = NOTE.read_text("utf-8")
    missing = [f"{old} -> {new}" for old, new in RENAMED.items() if old not in text or new not in text]
    assert not missing, missing


def test_e08_c6_the_release_note_tells_what_to_do():
    text = NOTE.read_text("utf-8")
    for sentence in ("Schedule again", "Rename the settings", "Rename the imports", "not read"):
        assert sentence in text


def test_e08_t08_c1_every_epic_criterion_has_a_test():
    """Each of E08-C1 to E08-C6 has a test that carries its ID."""
    names = {name for name in globals() if name.startswith("test_e08_c")}
    for number in range(1, 7):
        assert any(name.startswith(f"test_e08_c{number}_") for name in names), number


def test_e08_t08_c2_the_release_note_has_a_table_for_each_kind_of_name():
    text = NOTE.read_text("utf-8")
    assert text.count("\n| `") >= len(RENAMED) - 10
    for heading in ("Commands and options", "Settings, outbox and scheduler", "Library", "Folders and files of the project"):
        assert f"## {heading}" in text
