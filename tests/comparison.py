"""Generates tasks and tables from a fixed seed, and compares what `kostur` gives with the separate calculation of `tests/model.py`."""
import re
from collections import Counter, namedtuple
from datetime import date, timedelta
from decimal import Decimal
from random import Random

from kostur.compiler import compute_task
from tests import model
from tests.memory import World
from tests.model import Column, DatePart, Days, Parts, Period, Sum, Test, Text

Size = namedtuple("Size", "tasks rows steps")
SIZES = {"small": Size(1500, (3, 8), (1, 3)), "medium": Size(400, (30, 60), (3, 5)), "large": Size(40, (300, 900), (5, 8)),
         "files": Size(1100, (3, 12), (1, 5))}  # several files, and steps of a library (E10)
SOURCE = {"Müşteri": "text", "Şehir": "text", "Teslim Şehri": "text", "Tutar": "number", "Ödenen": "number", "Vade": "date",
          "Paid by": "text", "Ödeme Tarihi": "date", "Ödendi": "bool"}
PEOPLE = ["Işık", "IŞIK", "ışık", "İnci", "inci", "INCI", "Şule Öz", "Çağrı", "Ürün, Gıda ve Ort.", "Zeynep"]
CITIES = ["İzmir", "izmir", "Iğdır", "IĞDIR", "Aydın", "Muğla", "Çorum"]
WORDS = {"Müşteri": PEOPLE, "Şehir": CITIES, "Teslim Şehri": CITIES, "Paid by": ["Kart", "KART", "Havale", "Çek"]}
NEW = ["Kalan", "Gecikme", "Ay", "Oran", "Prim", "Sonuç", "Derece", "Özet", "Yeni Tarih", "İlk", "En Son", "Ortalama", "Adet",
       "Genel Toplam", "Açıklama", "Sıra", "Fark", "Dönem", "Ek", "Bakiye", "Pay", "Grup", "Uyarı", "Net", "Brüt", "Hedef", "Sapma",
       "Ara", "Son Hal", "Ölçü"]
TODAYS = [date(2026, 12, 31), date(2027, 1, 1), date(2027, 1, 4), date(2027, 2, 28), date(2028, 2, 29), date(2027, 3, 1), date(2027, 3, 31)]
NUMBER_TESTS = ["over", "under", "at least", "at most"]
DATE_TESTS = ["before", "after", "from", "until"]
PERIODS = [("last", "week"), ("last", "month"), ("last", "year"), ("this", "month"), ("last", None), ("next", None)]

STEMS = ["İzmir", "Iğdır", "ısparta", "Çorum", "çanakkale", "Şube 2", "Şube 10", "Ankara", "ankara-2"]
FOLDERS = ["Şubeler", "aylık raporlar", "veri/İstanbul"]
# A library is ASCII; some of these names are also columns of the task, which never meet
OWN = ["gap", "rate", "part", "level", "note", "Ay", "Net", "Fark", "Ek", "Pay", "Paid by"]
PARAMETERS = ["who", "amount", "due", "place", "flag", "other"]
STEP_WORDS = ["Tidy", "Settle", "Weigh", "Gather", "Arrange", "Prepare", "Shorten", "Mark", "Sift", "Level", "Order", "Close"]
TYPES = {"text": "text", "number": "number", "date": "date", "bool": "yes/no"}


class Case(namedtuple("Case", "seed today files library text tables notices forms met_by_all")):
    """`files` is {path: lines of cells}, also those that the task does not read."""

    @property
    def cells(self):
        return next(iter(self.files.values()))


class Redraw(Exception):
    """The step drawn has nothing to work on; another one is drawn."""


# What is written in the task

def written(name):
    return f"[{name}]" if name == "Paid by" else name


def columns(names):
    return ", ".join(map(written, names))


def plain(number):
    return f"{number:f}"


def write_condition(condition, texts):
    if isinstance(condition, Test):
        return texts[id(condition)]
    parts = (write_condition(part, texts) for part in condition.parts)
    return f" {condition.word} ".join(f"({p})" if isinstance(part, Parts) else p for part, p in zip(condition.parts, parts, strict=True))


def write_expression(expression):
    if isinstance(expression, Column):
        return written(expression.name)
    if isinstance(expression, DatePart):
        return f"{expression.part} of {written(expression.name)}"
    if isinstance(expression, Days):
        return f"{expression.count} days"
    if isinstance(expression, Text):
        return '"' + "".join(f"{{{written(p.name)}}}" if isinstance(p, Column) else p for p in expression.parts) + '"'
    if isinstance(expression, date):
        return "today"
    if not isinstance(expression, Sum):
        return plain(expression)
    left, right = write_expression(expression.left), write_expression(expression.right)
    product = expression.sign in "*/"
    if product and isinstance(expression.left, Sum) and expression.left.sign in "+-":
        left = f"({left})"
    if isinstance(expression.right, Sum) and (product or expression.right.sign in "+-"):
        right = f"({right})"
    return f"{left} {expression.sign} {right}"


# What is drawn

class Generator:
    def __init__(self, seed):
        self.random, self.forms, self.lines, self.notices, self.met_by_all = Random(seed), Counter(), [], [], set()
        size = SIZES[seed.split("-")[0]]
        self.today = self.random.choice(TODAYS)
        self.pool, self.library, self.step_words = NEW, [], list(STEP_WORDS)
        self.use, self.open, self.depth = "a.mem", "a.mem", 0
        if size is SIZES["files"]:
            self.draw_files(size)
        else:
            self.files = {"a.mem": [list(SOURCE)] + [self.row(n == 0) for n in range(self.random.randint(*size.rows))]}
            self.tables = [model.opened({"a.mem": self.read_file("a.mem")}, 5, SOURCE)[0]]
        for _ in range(self.random.randint(*size.steps)):
            self.step()

    @property
    def table(self):
        return self.tables[-1]

    @property
    def names(self):
        """The columns that may be named here, with their types."""
        return {name: kind for name, kind in self.table.types.items() if not name.startswith(model.HIDDEN)}

    @property
    def line(self):
        return 6 + len(self.lines)  # below the title, Import, Use, Do and Open

    def chance(self, share):
        return self.random.random() < share

    def pick(self, options):
        options = list(options)
        if not options:
            raise Redraw
        return self.random.choice(options)

    def some(self, options, most):
        options = list(options)
        return self.random.sample(options, self.random.randint(1, min(most, len(options)))) if options else self.pick(options)

    def of(self, *kinds):
        return [name for name, kind in self.names.items() if kind in kinds]

    def new_name(self):
        return self.pick(name for name in self.pool if name not in self.table.types)

    # The file

    def row(self, full):
        return ["" if not full and self.chance(0.2) else self.cell(name, kind) for name, kind in SOURCE.items()]

    def cell(self, name, kind):
        if kind == "text":
            return self.pick(WORDS[name])
        if kind == "number":
            return self.pick(["0", "5", "50", "50,0", "100", "99,99", "1.250,50", "1250,5", "-20", "12500", "0,1", "7,25"])
        if kind == "bool":
            return self.pick(["evet", "hayır", "yes", "no", "EVET"])
        day = self.day()
        return f"{day.day:02}.{day.month:02}.{day.year}" if self.chance(0.8) else day.isoformat()

    def day(self):
        """A day, often at the edge of a period."""
        today = self.today
        first = today.replace(day=1)
        edges = [today, first, (first - timedelta(days=1)).replace(day=1), today.replace(month=1, day=1),
                 today - timedelta(days=today.weekday()), today - timedelta(days=today.weekday() + 7),
                 (first + timedelta(days=32)).replace(day=1), date(today.year - 1, 1, 1)]
        if self.chance(0.7):
            return self.pick(edges) + timedelta(days=self.random.randint(-1, 1))
        return today + timedelta(days=self.random.randint(-60, 40))

    def read_file(self, path):
        """The rows of a file as spec 7.3 reads them, with their numbers."""
        header, *lines = self.files[path]
        return [(number, {name: read(cell, SOURCE[name]) for name, cell in zip(header, cells, strict=True)})
                for number, cells in enumerate(lines, 2) if any(cells)]

    def draw_files(self, size):
        """One file, several files or the files of a folder; the order of the columns differs from file to file."""
        way, folder = self.pick(["one", "several", "several", "every", "every"]), self.pick(FOLDERS)
        count = 1 if way == "one" else self.random.randint(1 if way == "every" else 2, 5)
        paths = [f"{stem}.{self.pick(['mem', 'mem', 'MEM'])}" for stem in self.random.sample(STEMS, count)]
        if way == "every":
            paths = [f"{folder}/{path}" for path in paths]
        elif way == "several":
            paths = [path if self.chance(0.6) else f"{folder}/{path}" for path in paths]
            if self.chance(0.2):
                paths.append(f"2026/{paths[0].split('/')[-1]}")  # the same name in another folder (B12)
        self.files = {}
        for path in paths:
            header = list(SOURCE) if not self.files else self.random.sample(list(SOURCE), len(SOURCE))
            rows = [dict(zip(SOURCE, self.row(not self.files and n == 0), strict=True)) for n in range(self.random.randint(*size.rows))]
            self.files[path] = [header] + [[row[name] for name in header] for row in rows]
        if way == "every":
            for other in ("old/İzmir.mem", "~$Ankara.mem", ".gizli.mem", "Çorum.txt"):
                self.files[f"{folder}/{other}"] = [["Başka"], ["1"]]
            paths = model.files_of(folder, ".mem", self.files)
        into = "Şube" if self.chance(0.6) else None
        self.open = f"every .mem in {folder}" if way == "every" else ", ".join(paths)
        self.use = self.open + (" as input" if way != "several" and self.chance(0.5) else "")
        self.open += f", file name as {into}" if into else ""
        self.forms["Open " + way] += 1
        self.forms["file name as"] += bool(into)
        table, self.notices = model.opened({path: self.read_file(path) for path in paths}, 5,
                                            {name: SOURCE[name] for name in self.files[paths[0]][0]}, into, way == "every")
        self.tables = [table]

    # Steps

    def step(self):
        kinds = [self.keep, self.keep, self.keep, self.fill, self.add, self.add, self.choose, self.choose, self.pick_rows, self.pick_rows,
                 self.total, self.summarize, self.sort]
        if self.depth or self.open != "a.mem":
            kinds += [self.call] * (6 if not self.depth else 1 if self.depth == 1 else 0)
        for _ in range(50):
            forms, met = Counter(), set()
            try:
                lines, result, notices = self.pick(kinds)(forms, met)
            except Redraw:
                continue
            if not result.rows and not self.chance(0.1):
                continue
            self.lines += lines
            self.forms += forms
            self.met_by_all |= met
            self.tables.append(result)
            self.notices += notices
            return
        raise Redraw  # no step fits this table

    def keep(self, forms, met):
        condition, text = self.condition(forms, met)
        verb = self.pick(["Keep", "Keep", "Remove"])
        forms[verb] += 1
        return [f"{verb} {text}"], *model.keep(self.table, self.line, self.today, condition, remove=verb == "Remove")

    def fill(self, forms, met):
        name = self.pick(name for name in self.names if any(row.values[name] is None for row in self.table.rows))
        kind = self.table.types[name]
        filling, text = self.literal(name, kind) if kind != "text" else ("bilinmiyor", '"bilinmiyor"')
        forms["Fill " + kind] += 1
        return [f"Fill {written(name)} with {text}"], *model.fill(self.table, self.line, self.today, name, filling)

    def add(self, forms, met):
        name = self.new_name()
        kind, expression = self.pick([self.calculation, self.calculation, self.date_calculation, self.date_part, self.template])(forms)
        text = f"Add {written(name)}: {write_expression(expression)}"
        return [text], *model.add(self.table, self.line, self.today, name, kind, expression)

    def calculation(self, forms, depth=0):
        def side():
            if depth < 2 and self.chance(0.3):
                return self.calculation(forms, depth + 1)[1]
            return Column(self.pick(self.of("number"))) if self.chance(0.6) else self.pick(map(Decimal, ["2", "0.5", "1.20", "-5", "100"]))
        sign = self.pick("+-*/")
        forms["calculation " + sign] += 1
        return "number", Sum(sign, side(), self.pick(map(Decimal, ["3", "4", "0.5", "7"])) if sign == "/" else side())

    def date_calculation(self, forms):
        day = self.today if self.chance(0.2) else Column(self.pick(self.of("date")))
        if moved := self.chance(0.6):
            day = Sum(self.pick("+-"), day, Days(self.pick([0, 1, 3, 14, 30])))
            forms["days"] += 1
        if moved and self.chance(0.6):
            return "date", day
        forms["date - date"] += 1
        return "number", Sum("-", day, Column(self.pick(self.of("date"))))

    def date_part(self, forms):
        part = self.pick(["month", "year"])
        forms[part + " of"] += 1
        return "text", DatePart(part, self.pick(self.of("date")))

    def template(self, forms):
        forms["template"] += 1
        return "text", Text(tuple(x for name in self.some(self.names, 3) for x in ("no: ", Column(name), " ")) + ("bitti",))

    def choose(self, forms, met):
        name, numbers = self.new_name(), self.chance(0.4)
        cases, lines = [], [f"Choose {written(name)}"]
        for _ in range(self.random.randint(1, 3)):
            result = self.choice(numbers)
            condition, text = self.condition(forms, met)
            cases.append((result, condition))
            lines.append(f"  {write_expression(result)} when {text}")
        otherwise = self.choice(numbers)
        lines.append(f"  {write_expression(otherwise)} otherwise")
        forms["Choose a number" if numbers else "Choose a text"] += 1
        return lines, *model.choose(self.table, self.line, self.today, name, "number" if numbers else "text", cases, otherwise)

    def choice(self, number):
        if number:
            return self.pick(map(Decimal, ["0", "0.05", "10", "-1"]))
        return self.template(Counter())[1] if self.chance(0.3) else Text((self.pick(["az", "çok", "Gecikmiş İş", "yok"]),))

    def pick_rows(self, forms, met):
        word = self.pick(["highest", "lowest", "latest", "earliest", "first"])
        column = None if word == "first" else self.pick(self.of("number" if word in ("highest", "lowest") else "date"))
        groups = [name for name in self.names if name != column]
        per = self.some(groups, 2) if groups and (word == "first" or self.chance(0.7)) else []
        if word == "first" and not per:
            raise Redraw
        count = self.random.randint(2, 4) if column and self.chance(0.5) else None
        forms["Keep " + word + (" per" if per else "")] += 1
        text = " ".join(filter(None, ["Keep", count and str(count), word, column and written(column), per and "per " + columns(per)]))
        return [text], *model.pick(self.table, self.line, self.today, count or 1, word, column, per)

    def total(self, forms, met):
        verb = self.pick(["Total", "Average", "Count"])
        column = None if verb == "Count" else self.pick(self.of("number"))
        by = self.by([column])
        name = column if column and self.chance(0.4) else self.new_name()
        forms[verb + (" by" if by else "")] += 1
        text = " ".join(filter(None, [verb, column and written(column), by and "by " + columns(by), "as", written(name)]))
        return [text], *model.summarize(self.table, self.line, self.today, by, [(self.line, verb.lower(), column, name)])

    def by(self, taken):
        groups = [name for name in self.names if name not in taken]
        return self.some(groups, 2) if groups and self.chance(0.8) else []

    def summarize(self, forms, met):
        by = self.by([])
        lines, results = ["Summarize" + (f" by {columns(by)}" if by else "")], []
        names = [name for name in self.pool if name not in by]
        for name in self.random.sample(names, self.random.randint(1, min(5, len(names)))):
            word = self.pick(["total", "average", "highest", "lowest", "latest", "earliest", "count"])
            fitting = [c for c in self.of("date" if word in ("latest", "earliest") else "number") if c not in by]
            column = None if word == "count" else self.pick(fitting)
            results.append((self.line + len(lines), word, column, name))
            lines.append("  " + " ".join(filter(None, [word, column and written(column), "as", written(name)])))
            forms["Summarize " + word] += 1
        return lines, *model.summarize(self.table, self.line, self.today, by, results)

    def sort(self, forms, met):
        column, down = self.pick(self.names), self.chance(0.5)
        forms["Sort " + self.table.types[column]] += 1
        text = f"Sort by {written(column)}" + (", highest first" if down else "")
        return [text], *model.sort(self.table, self.line, self.today, column, down)

    def call(self, forms, met):
        """A step of the library of this task, drawn with its body."""
        if not self.step_words:
            raise Redraw
        body = Body(self)
        result = model.out_of_body(body.table, body.outside)
        if not result.rows or not result.types:
            raise Redraw
        word = self.step_words.pop(0)
        given = [p for p in body.parameters if p[1] == "column" or re.search(rf"\b{p[0]}\b", "\n".join(body.lines))]
        self.library += [f"Step     {word}", *(f"  {name}  {kind}" for name, kind, _ in given), "Do"]
        above = len(self.library) + 2  # the name of the library and an empty line
        self.library += [*("  " + line for line in body.lines), ""]
        forms.update(body.forms)
        forms["library step" + (" in a library" if self.depth else "")] += 1
        forms["a column of its own"] += any(name in OWN for table in body.tables for name in table.types)
        forms["a column that is not given"] += any(name.startswith(model.HIDDEN) for name in body.table.types)
        for _, kind, _ in given:
            forms["parameter " + kind] += 1

        def place(line):
            return (self.line, line[1]) if isinstance(line, tuple) else (self.line, above + line)
        met.update(map(place, body.met_by_all))
        notices = [notice._replace(line=place(notice.line)) for notice in body.notices]
        return [word, *(f"  {name}  {text}" for name, _, text in given)], result, notices

    # Conditions

    def condition(self, forms, met):
        texts = {}
        condition = self.parts(forms, texts, 0)
        for joined in every_or(condition):
            if all(model.true(joined, row, self.today) for row in self.table.rows):
                met.add(self.line)
        text = write_condition(condition, texts)
        return condition, text

    def parts(self, forms, texts, depth):
        if self.chance([0.5, 0.7, 1][depth]):
            return self.test(forms, texts)
        word = self.pick(["and", "or"])
        forms[word + (" in parentheses" if depth else "")] += 1
        return Parts(word, tuple(self.parts(forms, texts, depth + 1) for _ in range(self.random.randint(2, 3))))

    def test(self, forms, texts):
        name = self.pick(self.names)
        kind = self.table.types[name]
        operators = ["is", "is not", "is any of", "is none of", "is empty", "is not empty", "contains"]
        operators += {"number": NUMBER_TESTS * 2, "date": DATE_TESTS * 2 + ["in"] * 6}.get(kind, [])
        operator = self.pick(operators)
        others, text = self.others(name, kind, operator, forms)
        forms[operator] += 1
        test = Test(name, operator, others)
        texts[id(test)] = " ".join(filter(None, [written(name), operator, text]))
        return test

    def others(self, name, kind, operator, forms):
        if operator in model.NO_DOUBT:
            return (), ""
        if operator == "in":
            word, unit = self.pick(PERIODS)
            days = None if unit else self.pick([1, 2, 7, 30, 60])
            forms[f"in {word} {unit or 'n days'}"] += 1
            return (Period(word, unit, days),), f"{word} {unit or f'{days} days'}"
        if operator == "contains":
            part = self.pick(["ı", "İ", "ŞI", "mi", "art", "5", "20", "evet"])
            return (part,), f'"{part}"' if self.chance(0.5) else self.bare(part)
        if operator in ("is any of", "is none of"):
            values, texts = zip(*(self.literal(name, kind) for _ in range(self.random.randint(2, 3))), strict=True)
            return values, ", ".join(texts)
        twins = [other for other in self.of(kind) if other != name]
        if twins and self.chance(0.35):
            forms["two columns: " + operator] += 1
            other = self.pick(twins)
            return (Column(other),), f"[{other}]" if operator in ("is", "is not") else written(other)
        value, text = self.literal(name, kind)
        return (value,), text

    def literal(self, name, kind):
        """(value, as it stands in the task); mostly a value of the column, so that equal values are met."""
        found = [row.values[name] for row in self.table.rows[:50] if row.values[name] is not None]
        if kind == "bool":
            value = self.chance(0.5)
            return value, self.pick(["yes", "evet"] if value else ["no", "hayır"])
        if kind == "text":
            value = self.pick(found or ["yok"])
            bare = any(value in words for words in WORDS.values()) and "," not in value and self.chance(0.7)
            return value, self.bare(value) if bare else f'"{value}"'
        if kind == "number":
            value = self.pick(found) if found and self.chance(0.7) else Decimal(self.random.randint(-50, 2000))
            return (value, plain(value)) if not re.search(r"\.\d{3}$", plain(value)) else (Decimal(50), "50")
        day = self.pick(found) if found and self.chance(0.6) else self.today - timedelta(days=self.random.randint(0, 40))
        ago = (self.today - day).days
        spoken = ["today"] if not ago else [f"{ago} days ago"] if ago > 0 else []
        return day, self.pick([f"{day.day}.{day.month}.{day.year}", day.isoformat(), *spoken])

    def bare(self, text):
        return text

    def text(self):
        """`Show` comes last, so that there is a step that sees the table of the step before it."""
        imports = "Import mem, own" if any(line.split()[0] in STEP_WORDS for line in self.lines) else "Import mem"
        steps = [f"Open {self.open}", *self.lines, "Show"]
        return "\n".join(["Test", imports, f"Use {self.use}", "Do", *("  " + line for line in steps)]) + "\n"


class Body(Generator):
    """The `Do` of a library step. It sees the columns it is given under the names of its parameters, and those it makes."""

    def __init__(self, caller):
        self.random, self.today, self.depth = caller.random, caller.today, caller.depth + 1
        self.forms, self.lines, self.notices, self.met_by_all = Counter(), [], [], set()
        self.library, self.step_words, self.open = caller.library, caller.step_words, ""
        given = dict(zip(caller.some(caller.names, 5), self.random.sample(PARAMETERS, len(PARAMETERS)), strict=False))
        free = [name for name in caller.pool if name not in caller.table.types]
        made = dict(zip(["result", "second"], self.random.sample(free, min(len(free), self.random.randint(0, 2))), strict=False))
        self.parameters = [(name, "column", written(column)) for column, name in given.items()]
        self.parameters += [(name, "new column", written(column)) for name, column in made.items()]
        self.outside = {name: column for column, name in given.items()} | made
        self.pool = [*made, *self.random.sample(OWN, 5)]
        self.tables = [model.into_body(caller.table, given)]
        for _ in range(self.random.randint(1, 4)):
            self.step()

    @property
    def line(self):
        return 1 + len(self.lines)

    def bare(self, text):
        return text if text.isascii() else f'"{text}"'

    def literal(self, name, kind):
        value, text = super().literal(name, kind)
        text = text if text.isascii() or text.startswith('"') else "no"
        taken = [name for name, _, _ in self.parameters]
        free = [name for name in ("limit", "border") if name not in taken]
        if not free or self.chance(0.7):
            return value, text
        self.parameters.append((free[0], TYPES[kind], text if kind != "text" or text.startswith('"') else f'"{text}"'))
        return value, free[0]


def read(cell, kind):
    if not cell:
        return None
    if kind == "number":
        return Decimal(cell.replace(".", "").replace(",", "."))
    if kind == "bool":
        return cell.lower() in ("evet", "yes")
    if kind == "date":
        return date.fromisoformat(cell if "-" in cell else "-".join(reversed(cell.split("."))))
    return cell


def every_or(condition):
    if not isinstance(condition, Parts):
        return []
    return ([condition] if condition.word == "or" else []) + [found for part in condition.parts for found in every_or(part)]


def generate(seed):
    drawn = Generator(seed)
    library = "\n".join(["Library own", "", *drawn.library])
    return Case(seed, drawn.today, drawn.files, library, drawn.text(), drawn.tables, drawn.notices, drawn.forms, drawn.met_by_all)


def seeds(size):
    return [f"{size}-{number}" for number in range(SIZES[size].tasks)]


# The comparison

_ROWS = re.compile(r" is empty: (.*?)\.(?: |$)")
_FILES = re.compile(r"(?:is '(.*?)' for the rows of | opened: )(.*?)(?:; they cannot .*)?$")
_TIES = re.compile(r"Taken: (.*?)\. Not taken: (.*?)\.(?: |$)")


def place(diagnostic):
    """The line of the task; inside a library step also the line of the library."""
    return (diagnostic.line, int(diagnostic.where.split(" line ")[1])) if diagnostic.where else diagnostic.line


def said(diagnostic):
    """A notice of the program in the form of the model: the line, the code, and the number and places of the rows."""
    if diagnostic.code == "B10":
        found = _TIES.search(diagnostic.message).groups()
    elif diagnostic.code in ("B12", "B13"):
        stem, files = _FILES.search(diagnostic.message).groups()
        files = tuple(re.split(", " if stem is None else " and ", files))
        found = files if stem is None else (stem, files)
    else:
        found = int(re.search(r"(\d+) rows? ", diagnostic.message)[1]), _ROWS.search(diagnostic.message)[1]
    return model.Notice(place(diagnostic), diagnostic.code, found)


def accepted(case):
    """(the world, whether the program takes the task). It refuses only an `or` that every row meets (K314)."""
    world = World(case.files, {"own": case.library}, case.today)
    refused = [d for d in world.check(case.text).report.sorted() if d.code.startswith("K")]
    if any(d.code != "K314" or place(d) not in case.met_by_all for d in refused):
        raise AssertionError(report(case, "The program refuses the task", refused, []))
    return world, not refused


def compare_tables(case):
    """Compares the table after every step: columns, values, order and the rows they come from. False if the task is refused (K314)."""
    world, taken = accepted(case)
    if not taken:
        return False
    compiled, tables = world.check(case.text), []
    compute_task(compiled, world.host, lambda depth, step, before, after: depth or tables.append(before))
    tables = tables[1:]  # what each step finds is the table of the step before it; `Open` finds nothing
    for number, (real, expected) in enumerate(zip(tables, case.tables, strict=True)):
        real_rows = [(list(row.values.items()), sorted(row.origin)) for row in real.rows]
        expected_rows = [(list(row.values.items()), list(row.origin)) for row in expected.rows]
        if list(real.columns) != list(expected.types) or real_rows != expected_rows:
            step = f"step {number}" if number else "Open"
            raise AssertionError(report(case, f"The table after {step} is wrong", real_rows, expected_rows))
    return True


def compare_notices(case):
    """Compares every notice: its line, its code and the rows it names."""
    world, taken = accepted(case)
    if taken:
        compiled, _, _ = world.compute(case.text)
        real, expected = (sorted(map(str, notices)) for notices in (map(said, compiled.report.sorted()), case.notices))
        if real != expected:
            raise AssertionError(report(case, "The notices are wrong", real, expected))


def report(case, what, real, expected):
    return "\n".join([f"{what} (seed {case.seed}, today {case.today})", "", case.text, "own.lib:", case.library,
                      *(line for path, rows in case.files.items() for line in (f"{path}:", *map("|".join, rows), "")),
                      "The program gives:", *map(str, real), "", "The separate calculation gives:", *map(str, expected)])
