"""The criteria of epic E02 (join)."""
import hashlib

import pytest

from kostur.drivers import Source, Target
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.values import canonical
from kostur_libs.excel import driver as workbook
from tests.memory import World, task
from tests.spec_tables import ROOT

# sha256 (first 16 characters) of the results kept for the samples; they must never change unintended.
# E08 translated the messages of the program, so the hashes were renewed after reading the diff of tests/expected.
RESULTS_OF_0_1_0 = {
    "bolge/abd-siparisleri.txt": "9e97b575ba60a2cc",
    "eposta/gercek-gonderim.txt": "9e13a8608d7b88d9",
    "eposta/haftalik-tahsilat.txt": "ef57e2c3beef7775",
    "eposta/hatirlatma.txt": "108649ab079b22f6",
    "gizlilik/maskeli-liste.txt": "cee04286fb8fb90a",
    "gizlilik/telefon-gizle.txt": "cd749673b2525854",
    "kutuphane/cok-gecikenler.txt": "9e8ee1c7e58e94a7",
    "kutuphane/ozet-liste.txt": "7a8c08c2811e76d5",
    "rapor/aciliyet.txt": "bb1d45a5deae3fbf",
    "rapor/temsilci-raporu.txt": "27de6b38a5a67279",
    "temel/azalan-stok.txt": "e2573235e20c8fd4",
    "temel/borc-raporu.txt": "a2d25d9e466ffec7",
    "temel/odeme-durumu.txt": "cb4a02bb1d36c611",
    "temel/stok-degeri.txt": "59973892237b6b9c",
}


def test_e02_c1_join_of_500_items_reaches_the_draft_in_file_order():
    rows = ["k|e|n"] + [f"M1|a@x|item {i}" for i in range(500)]
    world = World({"a.mem": rows}, answers=["e"])
    text = task('Open a.mem\nJoin n by k, e\nPost once per e\n  to e\n  body "{n}"', "mem, post", "a.mem, Post", "Ask me before Post")
    assert world.run(text)[:2] == (True, [])
    (to, body), = world.sent
    assert to == "a@x"
    assert body.split("\n") == [f"item {i}" for i in range(500)]


def test_e02_c2_the_results_of_the_samples_of_0_1_0_do_not_change():
    expected = ROOT / "tests" / "expected"
    for name, digest in RESULTS_OF_0_1_0.items():
        assert hashlib.sha256((expected / name).read_bytes()).hexdigest()[:16] == digest, name


def test_e02_c3_a_joined_text_is_written_to_excel_whole_or_the_task_stops():
    env = MemoryEnvironment()
    whole = "\n".join(f"item {i}" for i in range(500))
    workbook.write(Target("a.xlsx", env, canonical), ["n"], [[whole]])
    assert workbook.read(Source("a.xlsx", env))[1][1] == [whole]
    with pytest.raises(Fault) as fault:
        workbook.write(Target("b.xlsx", env, canonical), ["n"], [["x" * 40000]])
    assert "'n' sütunu" in fault.value.message and "b.xlsx" not in env.files


def test_e02_t06_c1_every_epic_criterion_has_a_test():
    """Each criterion of epic E02 has a test that carries its ID."""
    names = {
        name for name in globals() if name.startswith("test_e02_c")
    }
    for criterion in ("c1", "c2", "c3"):
        assert any(n.startswith(f"test_e02_{criterion}_") for n in names)
