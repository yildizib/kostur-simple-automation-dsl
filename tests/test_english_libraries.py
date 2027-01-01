"""E08-T05: the standard libraries have English names and English text."""
import re

from kostur_libs import LIBRARIES
from tests.memory import World, task
from tests.spec_tables import ROOT

TURKISH_LETTER = re.compile("[çğıöşüÇĞİÖŞÜ]")
# data, not messages: the product name and the Turkish spelling of a password key that is refused
DATA = re.compile(r"Koştur|\"şifre\"")
# the libraries whose data is Turkish or American
DATA_LIBRARIES = {"tr", "en-us"}
FILES = sorted(
    path for path in (ROOT / "libs").rglob("*")
    if path.suffix in {".py", ".lib"} and "__pycache__" not in path.parts and path.relative_to(ROOT / "libs").parts[0] not in DATA_LIBRARIES
)


def files_in(folder):
    """What is in a folder besides the cache that Python left there."""
    return [path for path in folder.rglob("*") if path.is_file() and "__pycache__" not in path.parts]


def test_e08_t05_c1_the_library_is_masking_and_maskeleme_is_unknown():
    assert "masking" in LIBRARIES.names() and "maskeleme" not in LIBRARIES.names()
    assert (ROOT / "libs" / "masking" / "masking.lib").is_file() and not files_in(ROOT / "libs" / "maskeleme")
    pyproject = (ROOT / "pyproject.toml").read_text("utf-8")
    assert "kostur_libs.masking.driver" in pyproject and "maskeleme" not in pyproject


def test_e08_t05_c1_importing_maskeleme_is_an_unknown_library():
    world = World({"a.mem": ["ad", "Ali"]})
    errors = world.check(task("Open a.mem", "mem, maskeleme", "a.mem")).report.errors
    assert errors and "maskeleme" in str(errors[0])


def test_e08_t05_c2_no_turkish_letter_is_left_in_the_drivers_and_the_library_files():
    assert {path.name for path in FILES} >= {"driver.py", "masking.lib", "csv.lib"}
    found = [
        f"{path.relative_to(ROOT)}:{number}: {line.strip()}"
        for path in FILES
        for number, line in enumerate(path.read_text("utf-8").splitlines(), 1)
        if TURKISH_LETTER.search(line) and not DATA.search(line)
    ]
    assert not found, "\n".join(found)


def test_e08_t05_c2_the_data_libraries_keep_their_names_and_their_data():
    assert {"tr", "en-us"} <= set(LIBRARIES.names())
    assert "hayır" in (ROOT / "libs" / "tr" / "tr.lib").read_text("utf-8")


def test_e08_t05_c3_the_scan_of_the_messages_covers_libs():
    names = {path.parent.name for path in FILES if path.name == "driver.py"}
    assert names >= {"csv", "excel", "smtp", "email", "regex", "masking"}
