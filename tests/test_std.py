"""The shipped libraries and drivers (spec 18)."""
import io
import re
from datetime import date
from decimal import Decimal as D

import openpyxl
import pytest

from kostur.compiler import Host, check_library, compile_task, compute_task, describe_file
from kostur.drivers import Fields, SendContext, Source, Target
from kostur.env import MemoryEnvironment
from kostur.errors import Fault
from kostur.runner import EffectRunner
from kostur.values import canonical
from kostur_libs import LIBRARIES
from kostur_libs.csv import driver as delimited
from kostur_libs.email import driver as outbox
from kostur_libs.excel import driver as workbook
from kostur_libs.maskeleme import driver as mask
from kostur_libs.regex import driver as patterns
from kostur_libs.smtp import driver as smtp
from tests.memory import task
from tests.spec_tables import SPEC

DRIVERS = {d.name: d for d in (
    delimited.DRIVER, workbook.DRIVER, outbox.DRIVER, patterns.REPLACE, patterns.EXTRACT, mask.DRIVER, smtp.DRIVER,
)}
LISTINGS = {re.match(r"Library (\S+)", b).group(1): b for b in re.findall(r"```lib\n(.*?)```", SPEC.split("\n## 18.")[1], re.S)}


def host(**files):
    return Host(MemoryEnvironment({n.replace("_", "."): d for n, d in files.items()}), DRIVERS, LIBRARIES)


def book(*rows, change=None):
    made = openpyxl.Workbook()
    for row in rows:
        made.active.append(row)
    if change:
        change(made)
    out = io.BytesIO()
    made.save(out)
    return out.getvalue()


def test_shipped_libraries_are_the_listings_of_the_spec():
    assert LIBRARIES.names() == sorted(LISTINGS)
    for name, text in LISTINGS.items():
        assert LIBRARIES.read(name).decode() == text


@pytest.mark.parametrize("name", LIBRARIES.names())
def test_each_library_checks_alone(name):
    assert check_library(LIBRARIES.read(name), name, host()).found == []


# csv

@pytest.mark.parametrize("data", ["Şehir;Tutar\r\nIğdır;1,5\r\n".encode(c) for c in ("utf-8", "utf-8-sig", "cp1254")])
def test_csv_encodings(data):
    table, *_ = describe_file("a.csv", host(a_csv=data))
    assert table.columns == ("Şehir", "Tutar") and table.rows[0].values == {"Şehir": "Iğdır", "Tutar": D("1.5")}


def test_csv_row_numbers_survive_line_breaks_in_cells():
    table, *_ = describe_file("a.csv", host(a_csv=b'a;b\n"x\ny";1\nz;2\n'))
    assert [r.place() for r in table.rows] == ["a.csv 2. satır", "a.csv 4. satır"]


def test_csv_with_an_open_quote():
    with pytest.raises(Fault) as fault:
        describe_file("a.csv", host(a_csv=b'a;b\n"x;1\n'))
    assert fault.value.code == "K404"


def test_csv_round_trip():
    env = MemoryEnvironment()
    delimited.write(Target("b.csv", env, canonical), ["ad", "n", "g", "v"], [['a;"b"\nc', D("1250.5"), date(2026, 1, 2), True], [None] * 4])
    assert env.files["b.csv"] == '\ufeffad;n;g;v\r\n"a;""b""\nc";1250,5;02.01.2026;evet\r\n;;;\r\n'.encode()


@pytest.mark.parametrize("text, separator", [
    ("a;b\nx;1,5\ny;2,5", ";"),  # decimal commas in every row
    ("Rapor, Ocak\nAd;Tutar\nAli;1,5", ";"),
    ("Tutar\n1,5\n2,5", ";"),  # one column stays one column
    ("a,b\nx,1.5\n\"p;q\",2", ","), ("a,b\nx;y,2\nz,3", ","), ("a,b", ","),
    ('a,b\n"1,250.50",x', ","), ("Liste,,\na,b,c\n1,2,3", ","),
    ("a\tb\n1,5\t2,5", "\t"), ("a;b\tc;d\n1;2;3", ";"), ("", ";"),
])
def test_csv_separator(text, separator):
    assert delimited.find_separator(text) == separator


@pytest.mark.parametrize("region, first", [("tr", '"a,b";1250,5'.replace('"', "")), ("en-us", '"a,b",1250.5')])
def test_csv_is_written_for_the_region_and_read_back(region, first):
    where = host(a_csv='ad;n\n"a,b";1250\n'.encode())
    text = task("Open a.csv\nAdd m: n + 0.5\nOnly ad, m\nSave as b.csv", f"csv, {region}", "a.csv, b.csv")
    compiled = compile_task(text.encode(), where)
    ctx = compute_task(compiled, where)
    assert EffectRunner(compiled.program, ctx, where.env).apply(ctx.effects)
    assert where.env.files["b.csv"].decode("utf-8-sig").splitlines()[1] == first
    again, *_ = describe_file("b.csv", where, region)
    assert again.rows[0].values == {"ad": "a,b", "m": D("1250.5")}


# xlsx

def test_xlsx_round_trip_keeps_types_and_never_writes_formulas():
    env = MemoryEnvironment()
    rows = [["=1+1", D("12.5"), date(2026, 1, 2), False, None], ["\x01a", D(3), None, None, "001"]]
    workbook.write(Target("b.xlsx", env, canonical), list("abcde"), rows)
    sheet = openpyxl.load_workbook(io.BytesIO(env.files["b.xlsx"])).active
    assert (sheet["A2"].value, sheet["A2"].data_type) == ("=1+1", "s")
    assert (sheet["B2"].value, sheet["C2"].is_date, sheet["C2"].number_format, sheet["D2"].value) == (12.5, True, "DD.MM.YYYY", "hayır")
    assert (sheet["E2"].value, sheet["A3"].value, sheet["E3"].value) == (None, "a", "001")


def fault_of(data):
    with pytest.raises(Fault) as fault:
        workbook.read(Source("a.xlsx", MemoryEnvironment({"a.xlsx": data})))
    return fault.value.code


def test_xlsx_faults():
    assert fault_of(b"not a workbook") == "K404"
    assert fault_of(book(["a"], ["=1+1"])) == "K407"

    def error(made):
        made.active["A2"].value, made.active["A2"].data_type = "#N/A", "e"
    assert fault_of(book(["a"], ["x"], change=error)) == "K408"


def test_xlsx_reads_only_the_first_sheet():
    data = book(["a"], [5], change=lambda made: made.create_sheet("iki").append(["b"]))
    assert describe_file("a.xlsx", host(a_xlsx=data))[0].columns == ("a",)


# email

@pytest.mark.parametrize("address, good", [("a@b", True), ("a.b@c.com", True), ("a@@b", False), ("@b", False), ("a@", False),
                                           ("a b@c", False), ("a@b;c@d", False), ("a@b,c", False), ("a@b\n", False), ("ab", False)])
def test_addresses(address, good):
    assert (outbox.validate({"to": address, "subject": "x", "body": ""}) is None) == good


def test_subject_must_be_one_line():
    assert outbox.validate({"to": "a@b", "subject": "x\ny", "body": ""})


def test_outbox_appends():
    env = MemoryEnvironment()
    for n in "12":
        outbox.send({"to": "a@b", "subject": n, "body": "m;m"}, SendContext(env, "T", date(2026, 12, 31)))
    lines = env.files["giden.csv"].decode("utf-8-sig").splitlines()
    assert lines == ["tarih;adres;konu;metin", '31.12.2026;a@b;1;"m;m"', '31.12.2026;a@b;2;"m;m"']


# regex and maskeleme

def calculate(steps, imports, cells=("x",)):
    text = task(f"Open a.csv\n{steps}\nOnly y", f"csv, {imports}", "a.csv")
    where = host(a_csv="\n".join(["m;n", *(f'"{c}";1' for c in cells)]).encode())
    compiled = compile_task(text.encode(), where)
    if not compiled.ok:
        return [d.code for d in compiled.report.errors]
    tables = []
    ctx = compute_task(compiled, where, lambda depth, step, before, after: tables.append(after))
    return [r.values["y"] for r in tables[-1].rows] if ctx else [d.code for d in compiled.report.errors]


def test_rewrite_and_extract():
    rewrite = 'Rewrite\n  from m\n  pattern "\\d{4}"\n  with "\\\\1"\n  into y'
    assert calculate(rewrite, "regex", ("tel 1234", "yok", "")) == ["tel \\1", "yok", None]
    assert calculate('Extract\n  from m\n  pattern "SP-(\\d+)"\n  into y', "regex", ("SP-10 SP-11", "yok")) == ["10", None]
    assert calculate('Extract\n  from m\n  pattern "SP-\\d+"\n  into y', "regex", ("a SP-10",)) == ["SP-10"]


def test_empty_text_written_in_the_task_reaches_the_driver():
    """`with ""` deletes; an empty cell still gives an empty result."""
    delete = 'Rewrite\n  from m\n  pattern " "\n  with ""\n  into y'
    assert calculate(delete, "regex", ("0533 222 33 44", "0532", "")) == ["05332223344", "0532", None]
    assert calculate('Rewrite\n  from m\n  pattern "-"\n  with " "\n  into y', "regex", ("a-b",)) == ["a b"]


def test_bad_pattern_is_found_while_checking():
    assert calculate('Extract\n  from m\n  pattern "("\n  into y', "regex") == ["K209"]


def test_mask():
    steps = "Mask\n  from m\n  first {}\n  last {}\n  into y"
    assert calculate(steps.format(2, 1), "maskeleme", ("abcdef", "abc", "ab", "")) == ["ab***f", "***", "**", None]
    assert calculate(steps.format(1, 0), "maskeleme", ("abc",)) == ["a**"]
    assert calculate(steps.format("-1", 0), "maskeleme") == ["K507"]
    assert calculate(steps.format("1.5", 0), "maskeleme") == ["K507"]


def test_mask_uses_canonical_text():
    fields = Fields({"from": D("1250.5"), "first": D(1), "last": D(1)}, canonical)
    assert mask.mask(fields) == "1****5"
