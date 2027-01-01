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
# E08 translated the messages (T01-T05) and the sample names (T06); the hashes were renewed after reading the diff.
RESULTS_OF_0_1_0 = {
    "region/us-orders.txt": "73bd341ec7afaa49",
    "email/real-sending.txt": "113fd8dc5cb0e600",
    "email/weekly-collection.txt": "4b1b8f26a086a9b8",
    "email/reminder.txt": "f94c2b95197c529a",
    "privacy/masked-list.txt": "d49d51a4f3750813",
    "privacy/hide-phone.txt": "d0c633ddf4a8cc88",
    "library/very-late.txt": "0abda367251f57ba",
    "library/summary-list.txt": "96d0c5c4e5a5fee4",
    "report/urgency.txt": "015a1f09cb56335e",
    "report/representative-report.txt": "5cfa60c4931d5622",
    "basics/low-stock.txt": "320909ac5a9ad478",
    "basics/debt-report.txt": "23c6775c61c14e84",
    "basics/payment-status.txt": "6744a35ef7f8b832",
    "basics/stock-value.txt": "2be5ce96fc891c60",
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
    assert "column 'n'" in fault.value.message and "b.xlsx" not in env.files


def test_e02_t06_c1_every_epic_criterion_has_a_test():
    """Each criterion of epic E02 has a test that carries its ID."""
    names = {
        name for name in globals() if name.startswith("test_e02_c")
    }
    for criterion in ("c1", "c2", "c3"):
        assert any(n.startswith(f"test_e02_{criterion}_") for n in names)
