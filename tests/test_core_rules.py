"""Rules the core package must keep (spec 0)."""
import re

import pytest

from tests.spec_tables import ROOT

FILES = sorted((ROOT / "kostur").rglob("*.py"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: str(p.relative_to(ROOT)))
def test_core_stays_pure(path):
    source = path.read_text(encoding="utf-8")
    assert not re.search(r"xlsx|csv|e-?mail", source, re.I)
    assert "kostur_libs" not in source
    if path.relative_to(ROOT / "kostur").as_posix() != "scheduler/common.py":
        assert not re.search(r"^\s*(?:import|from) (?:threading|subprocess|multiprocessing|socket)\b", source, re.M)
    if path.name not in ("env.py", "cli.py"):
        assert not re.search(r"\bopen\(|\bprint\(|\binput\(|date\.today|datetime\.now", source, re.M)
        if "scheduler" not in path.parts:
            assert not re.search(r"^\s*(?:import|from) (?:os|pathlib|sys)\b", source, re.M)
