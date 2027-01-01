"""E08-T13: what the review and the verification of epic E08 found stays corrected."""
import ast
import re
import subprocess

import pytest

from kostur.runner import EffectRunner
from tests import test_english_document_names as names
from tests.memory import World, task
from tests.spec_tables import ROOT

TURKISH_LETTER = re.compile("[çğışöüÇĞİŞÖÜ]")
# Words of the old messages that have no Turkish letter, so that a search for the letters misses them.
OLD_WORDS = set(
    "bir iki kez ve ya da de ile ise veya daha sonra tek eksik fazla yeniden yerine olan olmayan olur olmaz olamaz olabilir olarak burada "
    "dosya dosyada sunucu onay bekleyen bekliyor parametresi kelimesi zamanlama hesapta listeler sistem sistemde oturum adres tablo "
    "tabloda izin bildirim kendi taslak fazladan parantez karakter tarih tarihinde takvimde takvimin sabit desteklemiyor desen ister "
    "bulundu durdu duruldu durduruldu sonucu standart deneyin metinde ikinci kurulu bilgisayar bilinmiyor eklenir gider gelir konu "
    "kabul etmedi reddetti koptu silindi okunamaz gerekir zaten listesinde gruba ekranda parola verin ekleyin koyun kaydedin".split()
)
# Python and the data of a Turkish file use these on purpose
DATA_WORDS = {"evet", "hayir"}


def old_words(text):
    return sorted(OLD_WORDS & set(re.findall(r"[a-z]+", text.lower())))


def texts(path):
    """(line, text) of every string of a module, or of every line of a library file."""
    source = path.read_text("utf-8")
    if path.suffix != ".py":
        return list(enumerate(source.splitlines(), 1))
    return [(n.lineno, n.value) for n in ast.walk(ast.parse(source)) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def test_e08_t13_c1_the_error_guide_and_the_spec_quote_the_english_messages():
    guide = (ROOT / "docs/language/errors.md").read_text("utf-8")
    spec = (ROOT / "docs/language/spec.md").read_text("utf-8").split("## 15. Diagnostic codes")[1].split("\n## ")[0]
    columns = r"Müşteri( Kodu)?|Müsteri|E-posta"  # names in the data of the examples
    for name, text in (("errors.md", guide), ("spec.md", spec)):
        found = [line for line in text.splitlines() if TURKISH_LETTER.search(re.sub(columns, "", line)) or old_words(line)]
        assert found == [], name
    assert "Format: `Line <n>: <message> [<code>]`" in spec


@pytest.mark.parametrize("quote, module", [
    ("is in more than one row", "kostur/verbs/match.py"), ("is in two rows", "kostur/calls.py"),
    ("has an Excel error in cell", "libs/excel/driver.py"), ("Division by zero", "kostur/evaluate.py"),
    ("No match in", "kostur/verbs/match.py"), ("is empty, skipped", "kostur/calls.py"), ("Sent before, skipped", "kostur/history.py"),
])
def test_e08_t13_c1_a_quoted_message_is_one_the_program_has(quote, module):
    assert quote in (ROOT / "docs/language/errors.md").read_text("utf-8")
    assert quote in (ROOT / module).read_text("utf-8")


def test_e08_t13_c2_a_folder_with_only_a_cache_does_not_count(tmp_path, monkeypatch):
    folder = tmp_path / "libs" / "maskeleme"
    (folder / "__pycache__").mkdir(parents=True)
    (folder / "__pycache__" / "driver.cpython-311.pyc").write_bytes(b"")
    monkeypatch.setattr(names, "ROOT", tmp_path)
    monkeypatch.setattr(names, "tracked", list)
    assert names.names_on_disk() == []
    (folder / "driver.py").write_text("")
    assert names.names_on_disk() == [str(path.relative_to(tmp_path)) for path in (folder, folder / "driver.py")]


def test_e08_t13_c3_the_lock_file_of_uv_is_ignored_and_not_in_the_repository():
    listed = subprocess.run(["git", "ls-files", "uv.lock"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    assert listed == ""
    assert "uv.lock" in (ROOT / ".gitignore").read_text("utf-8").splitlines()


def test_e08_t13_c4_no_word_of_the_old_messages_is_left():
    files = [p for root in ("kostur", "libs") for p in (ROOT / root).rglob("*.*")
             if p.suffix in (".py", ".lib") and "__pycache__" not in p.parts]
    assert len(files) > 30
    found = [f"{p.relative_to(ROOT)}:{line}: {words}" for p in files for line, text in texts(p) if (words := old_words(text))]
    assert found == []


@pytest.mark.parametrize("body, message", [
    ("Only ad, ad", "The column 'ad' is listed twice."),
    ("Join ad by il, il", "The column 'il' is listed twice in 'by'."),
    ("Keep ad is 31.02.2026", "'31.02.2026' is not a date on the calendar."),
    ("Choose x\n  \"a\"", 'It is written like this: "<template>" when <condition>  or  "<template>" otherwise'),
])
def test_e08_t13_c4_the_messages_of_a_task_are_english(body, message):
    errors = World({"a.mem": ["ad|il", "Ali|Van"]}).check(task(f"Open a.mem\n{body}", "mem", "a.mem")).report.errors
    assert message in [e.message for e in errors]


@pytest.mark.parametrize("library, message", [
    ("Library x\n\nDo\n", "'Do' cannot be here."),
    ("Library x\n\nStep     Foo\n  a        text\nNative   foo\n",
     "It is written like this: Native send with <driver>  or  Native calculate with <driver>, gives <result-type>"),
])
def test_e08_t13_c4_the_messages_of_a_library_are_english(library, message):
    world = World({"a.mem": ["ad", "Ali"]}, {"x": library})
    errors = world.check(task("Open a.mem", "mem, x", "a.mem")).report.errors
    assert any(e.message.startswith(message) for e in errors), errors


def test_e08_t13_c4_the_message_of_a_sending_that_stops_is_english():
    world = World({"a.mem": ["ad|adres", "Ali|ali@x"]}, answers=["y"])
    world.fail_after = 0
    steps = "Open a.mem\nPost every time\n  to adres\n  body ad"
    compiled, ctx, _ = world.compute(task(steps, "mem, post", "a.mem, Post", "Ask me before Post"))
    assert not EffectRunner(compiled.program, ctx, world.env).apply(ctx.effects)
    (stopped,) = compiled.report.errors
    assert stopped.message.startswith("Post stopped: ") and stopped.message.endswith("0 of 1 records are done.")
