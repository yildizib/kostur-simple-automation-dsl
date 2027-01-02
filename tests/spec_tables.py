"""Reads the conformance tables straight from the normative spec."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = (ROOT / "docs/language/spec.md").read_text(encoding="utf-8")


def rows(section):
    body = re.search(rf"^### {re.escape(section)} .*?\n(.*?)(?=^##)", SPEC, re.M | re.S).group(1)
    table = [line for line in body.splitlines() if line.startswith("|")][2:]
    return [[cell.strip().strip("`") for cell in line.strip("|").split("|")] for line in table]


def as_before_e14(result):
    """A kept result with the older notice of `Match`, without the count of rows: the older fingerprints still prove the rest."""
    return re.sub(r"(No match in .+?) for \d+ of \d+ rows?: ", r"\1: ", result)
