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
    "bolge/abd-siparisleri.txt": "5a5221579afa3adb",
    "eposta/gercek-gonderim.txt": "f2246c68a91d19cc",
    "eposta/haftalik-tahsilat.txt": "dbdf0f315e4b65eb",
    "eposta/hatirlatma.txt": "c515a595b1d905ea",
    "gizlilik/maskeli-liste.txt": "4a96cda539f0fc00",
    "gizlilik/telefon-gizle.txt": "c25557d26f1ece37",
    "kutuphane/cok-gecikenler.txt": "d775e097042406b7",
    "kutuphane/ozet-liste.txt": "c1849f52a089bebb",
    "rapor/aciliyet.txt": "706ef608f5bf9d97",
    "rapor/temsilci-raporu.txt": "d00d0f3ffdce4064",
    "temel/azalan-stok.txt": "1916d95194a65780",
    "temel/borc-raporu.txt": "c2c1c3779a41f494",
    "temel/odeme-durumu.txt": "45b1f01543137cb8",
    "temel/stok-degeri.txt": "c22c76bf11f7096a",
}


def test_e02_c1_join_of_500_items_reaches_the_draft_in_file_order():
    rows = ["k|e|n"] + [f"M1|a@x|item {i}" for i in range(500)]
    world = World({"a.mem": rows}, answers=["y"])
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
