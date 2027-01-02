"""The criteria of epic E02 (join)."""
import hashlib

import pytest

from kostur.drivers import Source, Target
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.values import canonical
from kostur_libs.excel import driver as workbook
from tests.memory import World, task
from tests.spec_tables import ROOT, as_before_e14

# sha256 (first 16 characters) of the results kept for the samples; they must never change unintended.
# E08 translated the messages (T01-T05) and the sample names (T06), and T11 moved the English set to `en/` with English data;
# the hashes were renewed after reading the diff. E09 changed the sentence of one condition in weekly-collection (T01)
# and the sentences about `Total` and `Count`, which now name the new column (T07); the numbers are the same (test_named_totals.py).
# E10 tells in `explain` which files are read and which are written (T01), and what becomes of an
# old result (T02); nothing else in these files changed.
RESULTS_OF_0_1_0 = {
    "region/us-orders.txt": "9d9765c1a6f0cf7e",
    "email/real-sending.txt": "68966c2a00f5c72b",
    "email/weekly-collection.txt": "5788566599bb3b68",
    "email/reminder.txt": "3a385fa77ea772a5",
    "privacy/masked-list.txt": "825a08e98de94545",
    "privacy/hide-phone.txt": "51afa45916afa3f2",
    "library/very-late.txt": "8306f1c0f3a96df8",
    "library/summary-list.txt": "9851a6f3f108187d",
    "report/urgency.txt": "e8f0142bea43dbda",
    "report/representative-report.txt": "136aa74d7d4b5558",
    "basics/low-stock.txt": "b5724ed759af7b0a",
    "basics/debt-report.txt": "0f140fcdf4964a2e",
    "basics/payment-status.txt": "48f57a80ea665038",
    "basics/stock-value.txt": "e8ee1d675a190488",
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
        assert hashlib.sha256(as_before_e14((expected / name).read_bytes().decode()).encode()).hexdigest()[:16] == digest, name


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
