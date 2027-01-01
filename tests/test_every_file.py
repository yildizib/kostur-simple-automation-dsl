"""E10-T05: all files of a folder are opened as one table (spec 7.6)."""
import os
from unicodedata import normalize

import pytest

from kostur import cli, env
from kostur.compiler import compute_task
from tests.memory import World, task
from tests.test_several_files import run

EVERY = "Open every .mem in in-box"
USE = "every .mem in in-box"


def rows(*names):
    return ["name|amount", *(f"{name}|1" for name in names)]


def world(**files):
    return World({f"in-box/{name}": data for name, data in files.items()} | {"a.mem": rows("Own")})


def named(made, steps=EVERY, **options):
    return [row[0] for row in run(made, steps, **{"use": USE, **options})[1]]


def test_e10_t05_c1_all_files_of_the_type_by_name():
    made = world(**{"b.mem": rows("B1", "B2"), "ç.mem": rows("Ç"), "C.MEM": rows("C"), "d.mem": rows("D"), "1.mem": rows("One")})
    assert named(made) == ["One", "B1", "B2", "C", "Ç", "D"]
    columns, found, _ = run(made, EVERY + ", file name as [File]", use=USE)
    assert columns == ("name", "amount", "File") and [row[2] for row in found] == ["1", "b", "b", "C", "ç", "d"]


def test_e10_t05_c1_use_says_it_in_the_same_words():
    made = world(**{"a.mem": rows("A"), "b.mem": rows("B")})
    for use in (USE, USE + " as input", "every .MEM in in-box"):
        assert made.codes(task(EVERY, use=use)) == ["B13"], use
    found, = made.check(task(EVERY, use="in-box/a.mem, in-box/b.mem")).report.errors
    assert (found.code, found.message) == ("K310", f"{USE} is not allowed; add {USE} to the Use line.")
    for other in ("every .mem in other", "every .csv in in-box"):
        assert made.codes(task(EVERY, use=other))[0] in ("K310", "U01") and not made.check(task(EVERY, use=other)).ok


def test_e10_t05_c1_use_lets_a_file_of_the_folder_be_opened_by_its_name_but_not_written():
    made = world(**{"a.mem": rows("A"), "b.mem": rows("B")})
    assert made.codes(task("Open in-box/b.mem", use=USE)) == []
    assert made.codes(task("Open in-box/b.mem\nSave as in-box/c.mem", use=USE)) == ["K310"]
    assert made.codes(task("Open a.mem", use="a.mem, " + USE)) == ["U01"]


@pytest.mark.parametrize("line, code", [
    ("Open every mem in in-box", "K203"), ("Open every .mem", "K203"), ("Open every .mem in", "K203"), ("Open every", "K203"),
    ("Open every .mem in in-box, a.mem", "K203"), ("Open a.mem, every .mem in in-box", "K107"),
    ("Open every .mem in ../in-box", "K402"), ("Open every .mem in /in-box", "K402"), ("Open every .mem in in-box/", "K402"),
    ("Open every .mem in .", "K402"), ("Open a.mem\nMatch with every .mem in in-box by name", "K203"),
    ("Open a.mem\nMatch with a.mem, b.mem by name", "K203"),
])
def test_e10_t05_c1_other_spellings_are_refused(line, code):
    assert code in world(**{"a.mem": rows("A")}).codes(task(line, use=f"a.mem, {USE}"))


@pytest.mark.parametrize("use, code", [("every .mem in in-box as output", "K203"), ("every .mem in in-box as output replacing old", "K203"),
                                       ("every in-box", "K203"), ("every .mem in in-box/", "K402")])
def test_e10_t05_c1_other_spellings_in_use_are_refused(use, code):
    assert code in world(**{"a.mem": rows("A")}).codes(task("Open a.mem", use="a.mem, " + use))


def test_e10_t05_c2_lock_files_other_types_and_folders_inside_are_not_read():
    made = world(**{"a.mem": rows("A"), "~$a.mem": rows("lock"), ".hidden.mem": rows("hidden"), "a.txt": rows("text"),
                    "amem": rows("no point"), "old/a 2026.01.01.mem": rows("old"), "deep/x/b.mem": rows("deep")})
    assert named(made) == ["A"]
    assert made.codes(task("Open in-box/old/b.mem", use=USE)) == ["U01", "K310", "K403"]


def test_e10_t05_c2_a_folder_called_like_a_file_is_not_read(tmp_path):
    (tmp_path / "box" / "x.csv").mkdir(parents=True)
    (tmp_path / "box" / "a.csv").write_text("n\n1\n", "utf-8")
    assert env.LocalEnvironment(tmp_path).files_in("box") == ["a.csv"]
    assert env.LocalEnvironment(tmp_path).files_in("nothing") is None


TASK = "T\nUse every .csv in {0}, c.csv as output\nDo\n  Open every .csv in {0}\n  Save as c.csv\n"


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "box").mkdir()
    for name in ("b", "a"):
        (tmp_path / "box" / f"{name}.csv").write_text(f"n\n{name}\n", "utf-8")
    (tmp_path / "t.task").write_text(TASK.format("box"), "utf-8")
    return tmp_path


@pytest.mark.parametrize("command", ["try", "run", "prepare", "explain", "check"])
def test_e10_t05_c3_the_commands_list_the_opened_files(folder, capsys, command):
    assert cli.main([command, str(folder / "t.task")]) == 0
    assert "box/a.csv, box/b.csv" in capsys.readouterr().out


@pytest.mark.parametrize("command", ["try", "run", "prepare", "explain", "check"])
@pytest.mark.parametrize("state, message", [("empty", "There is no .csv file in the folder box."),
                                            ("missing", "The folder box was not found")])
def test_e10_t05_c3_an_empty_or_missing_folder_is_an_error(folder, capsys, command, state, message):
    for path in (folder / "box").iterdir():
        path.unlink()
    if state == "missing":
        (folder / "box").rmdir()
    assert cli.main([command, str(folder / "t.task")]) == 1
    found = capsys.readouterr()
    assert message in found.err + found.out and not (folder / "c.csv").exists()


def test_e10_t05_c3_the_folder_is_looked_at_once_per_run():
    made = world(**{"a.mem": rows("A")})
    compiled = made.check(task(EVERY + "\nShow", use=USE))
    made.env.files["in-box/b.mem"] = made.pack(rows("B"))
    tables = []
    compute_task(compiled, made.host, lambda depth, step, before, after: tables.append(after))
    assert len(tables[-1].rows) == 1


def test_e10_t05_c4_saving_where_the_next_run_would_read_is_refused():
    made = world(**{"a.mem": rows("A")})
    for target in ("in-box/new.mem", "in-box/new.MEM"):
        found, = made.check(task(f"{EVERY}\nSave as {target}", use=f"{USE}, {target} as output")).report.errors
        assert (found.code, found.message) == (
            "K312", f"{target} would be read by 'Open {USE}' in the next run. Save it in another folder.")
    assert "K312" in made.codes(task(f"{EVERY}\nSave as in-box/a.mem", use=f"{USE}, in-box/a.mem"))
    for target in ("new.mem", "in-box/sub/new.mem", "out/new.mem"):
        assert "K312" not in made.codes(task(f"{EVERY}\nSave as {target}", use=f"{USE}, {target} as output"))


def strict(monkeypatch):
    """A disk such as that of Linux, where the two forms of a letter are two names."""
    def lexists(path):
        folder = os.path.dirname(path) or "."
        return os.path.isdir(folder) and os.path.basename(path) in os.listdir(folder)
    monkeypatch.setattr(env.os.path, "lexists", lexists)


@pytest.mark.parametrize("disk", ["NFC", "NFD"])
@pytest.mark.parametrize("written", ["NFC", "NFD"])
def test_e10_t05_c5_turkish_names_in_both_unicode_forms(tmp_path, capsys, disk, written):
    place = tmp_path / normalize(disk, "şubeler")
    place.mkdir()
    for name in ("çorum", "İzmir"):
        (place / normalize(disk, name + ".csv")).write_text("n\n1\n", "utf-8")
    text = ("T\nUse every .csv in şubeler, şubeler/İzmir.csv, özet.csv as output\nDo\n  Open şubeler/İzmir.csv\n"
            "  Open every .csv in şubeler, file name as Şube\n  Keep Şube is any of çorum, İzmir\n  Save as özet.csv\n")
    (tmp_path / "t.task").write_text(normalize(written, text), "utf-8")
    assert cli.main(["run", str(tmp_path / "t.task")]) == 0, capsys.readouterr().err
    assert "şubeler/çorum.csv, şubeler/İzmir.csv" in capsys.readouterr().out
    assert (tmp_path / "özet.csv").read_text("utf-8-sig").splitlines() == ["n;Şube", "1;çorum", "1;İzmir"]


def test_e10_t05_c5_the_old_result_is_found_in_the_other_form(tmp_path, monkeypatch):
    strict(monkeypatch)
    old = tmp_path / normalize("NFD", "çıktı") / normalize("NFD", "özet.csv")
    old.parent.mkdir()
    old.write_text("old", "utf-8")
    place = env.LocalEnvironment(tmp_path)
    assert place._at("çıktı/özet.csv") == old
    assert place.exists("çıktı/özet.csv") and place.read_bytes("çıktı/özet.csv") == b"old"
    place.write_bytes("çıktı/özet.csv", b"new")
    assert old.read_text("utf-8") == "new" and len(list(old.parent.iterdir())) == 1
    assert place._at("çıktı/yeni.csv") == old.parent / "yeni.csv"
    assert place.identity("çıktı/özet.csv") == place.identity(normalize("NFD", "çıktı/özet.csv"))
