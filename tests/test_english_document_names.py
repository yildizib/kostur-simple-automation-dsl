import re
import subprocess

from tests.spec_tables import ROOT

# The closed record keeps the names it had; everything else must be English.
# The plans of 0.1.0 keep the paths the samples had then.
RECORD = ("docs/plan/", "docs/superpowers/brainstorm/", "docs/superpowers/plans/")
# The Turkish set of samples (E08-T11) has Turkish names by design; its kept results follow its names.
TURKISH_SET = ("samples/tr/", "tests/expected/tr/")
TURKISH_LETTERS = re.compile("[çğışöüÇĞİŞÖÜ]")
OLD_NAMES = {
    "dil", "eposta", "giden", "kilit", "bekleyen", "gonderilen", "zamanlayici", "maskeleme", "hatirlatma", "musteriler", "faturalar",
    "gizle", "gizlilik", "temel", "rapor", "kutuphane", "bolge", "tahsilat", "fiiller", "hatalar", "kutuphaneler", "ornekler", "tanim",
    "spec_tr", "turkce", "borc", "stok", "siparis", "arama", "liste", "abd", "telefon", "maskeli", "temsilci", "aciliyet", "odeme",
    "kalem", "gercek", "gonderim", "haftalik", "cok", "gecikenler", "ozet", "azalan", "degeri", "paylasim", "borclar",
}
# Not paths of the project: the release note (it names the old paths), the session file devflow writes,
# the fake files of the tests of the checks, a file that must be gone.
SKIPPED = (
    "tests/test_english_document_names.py", "docs/release-notes/0.2.0.md", "docs/SESSIONS.md", "AGENTS.md",
    "tests/test_checks.py", "tests/test_docs.py",
)
CACHES = {"__pycache__", ".pytest_cache"}
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")
PATH = re.compile(
    r"[\"'`]((?:docs|samples|libs|tests|kostur|checks|\.github)/[\w./-]+\.(?:md|py|task|lib|csv|xlsx|toml|yml|sh|json|txt))[\"'`]"
)


def tracked():
    out = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return out.splitlines()


def only_a_cache(path):
    """A folder that git removed, where Python left its cache."""
    inside = list(path.rglob("*")) if path.is_dir() else []
    return bool(inside) and all(p.name in CACHES or CACHES.intersection(p.relative_to(path).parts) or only_a_cache(p) for p in inside)


def names_on_disk():
    paths = set(tracked())
    for folder in (".kostur", "samples", "libs", "tests"):
        for path in (ROOT / folder).rglob("*"):
            if not CACHES.intersection(path.parts) and not only_a_cache(path):
                paths.add(str(path.relative_to(ROOT)))
    return sorted(p for p in paths if not p.startswith(RECORD + TURKISH_SET))


def test_e08_t07_c1_the_language_documents_have_english_names():
    assert sorted(p.name for p in (ROOT / "docs/language").iterdir()) == [
        "errors.md", "examples.md", "libraries.md", "overview.md", "spec.md", "verbs.md"]
    assert not (ROOT / "docs/dil").exists()


def test_e08_t07_c2_every_link_points_to_a_file_that_exists():
    broken = []
    for name in tracked():
        path = ROOT / name
        if path.suffix != ".md" or not path.exists():
            continue
        for target in LINK.findall(path.read_text("utf-8")):
            if "://" in target or target.startswith("mailto:"):
                continue
            if not (path.parent / target).exists():
                broken.append(f"{name} -> {target}")
    assert broken == []


def test_e08_t07_c2_every_path_named_in_the_code_and_the_documents_exists():
    missing = []
    for name in tracked():
        path = ROOT / name
        if name.startswith(RECORD) or not path.exists() or path.suffix not in (".py", ".md", ".yml", ".sh", ".toml"):
            continue
        if name in SKIPPED:
            continue
        for target in PATH.findall(path.read_text("utf-8")):
            if not (ROOT / target).exists():
                missing.append(f"{name} -> {target}")
    assert missing == []


def test_e08_t07_c3_no_file_or_directory_has_a_turkish_name():
    found = []
    for name in names_on_disk():
        for part in name.split("/"):
            words = re.split(r"[-_.]", part.lower())
            if TURKISH_LETTERS.search(part) or any(word in OLD_NAMES for word in words):
                found.append(name)
                break
    assert found == []
