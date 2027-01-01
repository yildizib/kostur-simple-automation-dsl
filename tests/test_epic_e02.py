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
# E08 translated the messages (T01-T05) and the sample names (T06), and T11 moved the English set to `en/` with English data;
# the hashes were renewed after reading the diff. E09 changed the sentence of one condition in weekly-collection (T01).
RESULTS_OF_0_1_0 = {
    "region/us-orders.txt": "4e31b101a6d08498",
    "email/real-sending.txt": "362e975ec463871d",
    "email/weekly-collection.txt": "905832277a8c3bf0",
    "email/reminder.txt": "8dff3177b4fe277e",
    "privacy/masked-list.txt": "ccdf59ccf21e0f76",
    "privacy/hide-phone.txt": "3261462a8b3d131e",
    "library/very-late.txt": "eadb75d42cd0f43b",
    "library/summary-list.txt": "161df05984760bd5",
    "report/urgency.txt": "684cd7cb57489432",
    "report/representative-report.txt": "91487e82d3eb87c6",
    "basics/low-stock.txt": "db941a8a2ccc0895",
    "basics/debt-report.txt": "d6459c0fb33ef995",
    "basics/payment-status.txt": "398f84b0cf97926f",
    "basics/stock-value.txt": "d350c40bf0181e93",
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
    expected = ROOT / "tests" / "expected" / "en"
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
