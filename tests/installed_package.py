"""The package as a user gets it: built, installed into a clean environment, and run far from the source.

The `end_to_end` check names this file. A plain `pytest` leaves it out, because the installation downloads openpyxl.
"""
import os
import shutil
import subprocess
import sys
from datetime import date

import pytest

from tests.spec_tables import ROOT

TASK = """Open invoices per customer

Import   excel, email
Use      faturalar.xlsx, musteriler.xlsx, Email

Do
  Open   faturalar.xlsx
  Keep   Ödendi is no
  Match  with musteriler.xlsx by Müşteri Kodu
  Total  Tutar by Müşteri, E-posta
  Email  once per E-posta
    to       E-posta
    subject  "Açık faturalarınız"
    body     "Sayın {Müşteri}, açık faturalarınızın toplamı {Tutar} TL."

Ask me   before Email
Problem  E-posta is empty: skip and tell me
"""


def run(*command, folder, **options):
    # Nothing of this Python or of this folder may help the installed package.
    env = {name: value for name, value in os.environ.items() if not name.startswith(("PYTHON", "COV", "VIRTUAL_ENV"))}
    done = subprocess.run([str(part) for part in command], cwd=folder, env=env, capture_output=True, encoding="utf-8", **options)
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    """The bin folder of an environment that holds only the built package and what it asks for."""
    base = tmp_path_factory.mktemp("package")
    source = base / "source"
    leave_out = shutil.ignore_patterns(".*", "__pycache__", "*.egg-info", "build", "dist")
    shutil.copytree(ROOT, source, ignore=leave_out)
    run(sys.executable, "-m", "build", "--wheel", "--outdir", base, source, folder=base)
    [wheel] = base.glob("*.whl")
    shutil.rmtree(source)
    run(sys.executable, "-m", "venv", base / "clean", folder=base)
    run(base / "clean" / "bin" / "python", "-m", "pip", "install", "--disable-pip-version-check", wheel, folder=base)
    return base / "clean" / "bin"


def test_e01_c1_e01_t03_c2_e01_t04_c2_from_excel_to_the_draft_of_an_email(clean, tmp_path):
    where = run(clean / "python", "-c", "import kostur, kostur_libs; print(kostur.__file__, kostur_libs.__file__)", folder=tmp_path)
    assert all(str(clean.parent) in path for path in where.split())
    for name in ("faturalar.xlsx", "musteriler.xlsx"):
        shutil.copy(ROOT / "samples" / "eposta" / name, tmp_path)
    (tmp_path / "acik.task").write_text(TASK, encoding="utf-8")
    days = {date.today()}
    keyboard, terminal = os.openpty()  # the approval is asked only at a terminal
    try:
        os.write(keyboard, b"e\n")
        run(clean / "kostur", "calistir", "acik.task", folder=tmp_path, stdin=terminal, timeout=60)
    finally:
        os.close(keyboard)
        os.close(terminal)
    days.add(date.today())
    assert (tmp_path / "giden.csv").read_bytes().decode("utf-8-sig") in {
        "tarih;adres;konu;metin\r\n"
        f"{day:%d.%m.%Y};demir@example.com;Açık faturalarınız;Sayın Demir Ltd, açık faturalarınızın toplamı 15.500,50 TL.\r\n"
        f"{day:%d.%m.%Y};ayse@example.com;Açık faturalarınız;Sayın Ayşe Yılmaz, açık faturalarınızın toplamı 6.300 TL.\r\n"
        for day in days
    }
