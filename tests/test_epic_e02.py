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

# sha256 (first 16 characters) of the results kept for the samples of 0.1.0; they must never change
RESULTS_OF_0_1_0 = {
    "bolge/abd-siparisleri.txt": "6a17a2376be62178",
    "eposta/gercek-gonderim.txt": "7f567d7d17a665dc",
    "eposta/haftalik-tahsilat.txt": "6b6e2b4176918d65",
    "eposta/hatirlatma.txt": "eb4ea02515500cfa",
    "gizlilik/maskeli-liste.txt": "85222fcae80a6238",
    "gizlilik/telefon-gizle.txt": "6883c829464e448c",
    "kutuphane/cok-gecikenler.txt": "c3e70c64ad4cb4d7",
    "kutuphane/ozet-liste.txt": "4390b1ba0a98a915",
    "rapor/aciliyet.txt": "d78d4391541e9e01",
    "rapor/temsilci-raporu.txt": "fe8f69b4cb83bd38",
    "temel/azalan-stok.txt": "84d30128e5c49d92",
    "temel/borc-raporu.txt": "4412de2b1870dd58",
    "temel/odeme-durumu.txt": "6e93da8a4c94c56b",
    "temel/stok-degeri.txt": "4602f2dcb42ec52c",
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
