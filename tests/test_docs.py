"""The documents: every example parses, the prose is English, every link leads somewhere."""
import re

import pytest

from kostur.parser import parse_library, parse_task
from tests.spec_tables import ROOT

BLOCK = re.compile(r"^```(task|lib)\n(.*?)^```$", re.M | re.S)
FOUND = [pytest.param(kind, text, id=f"{path.name}-{number}")
         for path in sorted((ROOT / "docs").rglob("*.md")) if "brainstorm" not in path.parts
         for number, (kind, text) in enumerate(BLOCK.findall(path.read_text(encoding="utf-8")))]


@pytest.mark.parametrize("kind, text", FOUND)
def test_e02_t03_c2_example_parses(kind, text):
    if kind == "task":
        _, found = parse_task(text)
    else:
        name = re.search(r"^Library (\S+)", text, re.M)[1]
        _, found = parse_library(text, f"{name}.lib")
    assert [str(d) for d in found] == []


def test_there_are_examples():
    assert len(FOUND) > 10


# The documents are English (docs/MEMORY.md). What stays Turkish, with the reason; a folder ends with a slash.
STAYS_TURKISH = {
    "docs/plan/E01-skeleton/": "a closed epic: its criteria are locked and its proofs name them",
    "docs/superpowers/brainstorm/": "the chat the project began with, kept as it was",
}
# The same for a part of a document; devflow does not let the plan of a closed epic change.
CLOSED_EPIC = re.compile(r"^### E01 skeleton\n.*?(?=^### )", re.M | re.S)
TURKISH_NAMES = ("Koştur",)
TURKISH_LETTER = re.compile(r"[çğışöüÇĞİŞÖÜ]")
# Words of a Turkish sentence that needs no Turkish letter; none of them is an English word.
TURKISH_WORD = re.compile(r"\b(ve|veya|bir|bu|ile|yok|olarak|olan|olur|gibi|daha|sonra|ama|ya|hangi|sadece|yeni|dosya|sonucu)\b", re.I)


def project_documents():
    """All documents but the proofs: devflow writes those, from the criteria of tasks.md and the names of the tests."""
    folders = [ROOT / name for name in ("docs", "libs", "samples")]
    paths = [*ROOT.glob("*.md"), *(path for folder in folders for path in folder.rglob("*.md"))]
    return sorted(path.relative_to(ROOT).as_posix() for path in paths if path.parent.name != "proofs")


def stays_turkish(name):
    return any(name.startswith(kept) if kept.endswith("/") else name == kept for kept in STAYS_TURKISH)


def turkish_lines(text):
    """The numbers and texts of the lines with Turkish prose; code, names in backticks and link targets do not count."""
    def blank(match):
        return "\n" * match[0].count("\n")

    prose = re.sub(r"^(`{3,}).*?^\1`*[ \t]*$", blank, text, flags=re.M | re.S)
    prose = re.sub(r"(`+)(?!`)(?:(?!\n\n)[^`])+?\1", blank, prose)
    prose = re.sub(r"\]\([^)\s]*\)|https?://\S+", "]", prose)
    for name in TURKISH_NAMES:
        prose = prose.replace(name, "")
    return [f"{number}: {line.strip()}" for number, line in enumerate(prose.split("\n"), 1)
            if TURKISH_LETTER.search(line) or TURKISH_WORD.search(line)]


@pytest.mark.parametrize("name", [name for name in project_documents() if not stays_turkish(name)])
def test_e02_t02_c1_document_is_english(name):
    text = (ROOT / name).read_text("utf-8")
    if name == "README.md":  # the one document in two languages: Turkish first, then English
        turkish, heading, english = text.partition("\n## English\n")
        assert turkish_lines(turkish) and heading
        text = english.partition("\n## Lisans / License\n")[0]
    if name == "docs/plan/plan.md":
        text, closed = CLOSED_EPIC.subn("", text)
        assert closed == 1
    assert turkish_lines(text) == []


@pytest.mark.parametrize("text, found", [
    ("The task stops.\nGörev durur.", ["2: Görev durur."]),
    ("Dosya yok.", ["1: Dosya yok."]),
    ("```\nGörev durur.\n```\nBu bir deneme.", ["4: Bu bir deneme."]),
    ("Koştur writes `Müşteri` and `dosya yok`, see [the list](language/overview.md).", []),
    ("A lone ` stays.\n\nGörev durur.\n\nAnother ` here.", ["3: Görev durur."]),
], ids=["letters", "words", "after-code", "names", "lone-backtick"])
def test_e02_t02_c1_turkish_prose_is_found(text, found):
    assert turkish_lines(text) == found


def test_e02_t02_c1_every_exception_is_in_use():
    documents = project_documents()
    for kept in STAYS_TURKISH:
        texts = [(ROOT / name).read_text("utf-8") for name in documents if name.startswith(kept)]
        assert any(turkish_lines(text) for text in texts), f"{kept} needs no exception"


@pytest.mark.parametrize("name", [
    "docs/language/verbs.md", "docs/language/errors.md", "docs/language/libraries.md", "docs/language/examples.md", "docs/language/spec.md",
    "docs/language/overview.md", "docs/skills/writing-kostur-tasks/SKILL.md", "libs/README.md", "samples/README.md",
])
def test_e02_t03_c1_language_document_is_covered(name):
    assert name in project_documents() and not stays_turkish(name)
    assert turkish_lines((ROOT / name).read_text("utf-8")) == []


def test_e02_t03_c3_the_turkish_spec_is_gone():
    assert not (ROOT / "docs/language/spec_tr.md").exists()
    # The plan, the session notes and the release note tell what happened to it; nothing else names it.
    record = ("docs/plan/", "docs/release-notes/")
    told = [name for name in project_documents() if not name.startswith(record) and name != "docs/SESSIONS.md"]
    assert [name for name in told if "spec_tr" in (ROOT / name).read_text("utf-8")] == []


@pytest.mark.parametrize("name", project_documents())
def test_e02_t03_c3_every_link_leads_to_a_file(name):
    links = re.findall(r"\]\(([^)\s#]+)[^)\s]*\)", (ROOT / name).read_text("utf-8"))
    local = [link for link in links if not re.match(r"[a-z]+:", link)]
    assert [link for link in local if not ((ROOT / name).parent / link).exists()] == []
