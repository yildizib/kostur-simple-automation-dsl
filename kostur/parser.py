"""Task files to syntax trees (spec 2, 4). Opens no files."""
import re

from . import ast
from .errors import SyntaxFault
from .library_parser import parse_library
from .lines import LIBRARY_ONLY, LOWER_NAME, SECTIONS, STEP_WORD, LineReport, content, head_of, names, read_lines
from .steps import StepReader
from .text import Src, is_file_name, parse_file, parse_name
from .values import fold

__all__ = ["parse_task", "parse_library"]

WHEN_FORMS = ("every day at 09:00", "every weekday at 09:00", "every Monday at 09:00", "every month on day 1 at 09:00")
WHEN = re.compile(r"every (?:month on day (?P<day>0?[1-9]|1\d|2[0-8])|(?P<days>\w+)) at "
                  r"(?P<hour>[01]?\d|2[0-3]):(?P<minute>[0-5]\d)", re.ASCII)
DAY_NAMES = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def parse_task(data, file=""):
    """(Task, diagnostics). The tree is always returned, however incomplete."""
    report = LineReport(file)
    parser = _TaskParser(report)
    try:
        lines = read_lines(data)
    except SyntaxFault as fault:
        report.fault(1, fault)
        return parser.task(file), report.sorted()
    parser.read(lines)
    return parser.task(file), report.sorted()


class _TaskParser:
    def __init__(self, report):
        self.report, self.steps = report, StepReader(report)
        self.title, self.when = "", None
        self.imports, self.uses, self.approvals, self.problems = [], [], [], []
        self.section, self.last, self.used = None, -1, set()

    def task(self, file):
        return ast.Task(self.title, tuple(self.imports), self.when, tuple(self.uses), self.steps.finish(),
                        tuple(self.approvals), tuple(self.problems), file)

    def read(self, lines):
        if not lines:
            self.report.add(1, "K102", "Görev boş; ilk satıra görevin adını yazın.")
            return
        first = lines[0]
        if head_of(first, SECTIONS):
            self.report.add(first.number, "K102", "Görevin adı eksik; ilk satır görevin adıdır ve bir bölüm kelimesiyle başlamaz.")
        else:
            self.title = re.sub(r"[ \t]+", " ", first.text)
            lines = lines[1:]
        do_line = None
        for line in lines:
            head = None if line.indented else head_of(line, SECTIONS)
            try:
                if head:
                    self.section = head[0]
                    if head[0] == "Do" and do_line is None:
                        do_line = line.number
                    self._section(*head, line.number)
                elif line.indented and self.section == "Do":
                    self.steps.feed(line)
                else:
                    raise self._stray(line)
            except SyntaxFault as fault:
                self.report.fault(line.number, fault)
        self.steps.finish()
        if not self.steps.seen:
            self.report.add(do_line or first.number, "K105", "Görevde adım yok; 'Do' altına en az bir adım yazın.", always=True)

    def _stray(self, line):
        if head := head_of(line, LIBRARY_ONLY):
            return SyntaxFault("K202", f"'{head[0]}' yalnızca .lib dosyasında kullanılır.")
        if line.indented and head_of(line, SECTIONS):
            return SyntaxFault("K104", f"Bölüm kelimesi satır başında, girintisiz yazılır: {line.text}")
        if not line.indented and self.section == "Do":
            self.steps.seen = True
            return SyntaxFault("K104", f"Adımlar girintili yazılır; satırın başına iki boşluk koyun: {line.text}")
        return SyntaxFault("K104", f"Bu satır anlaşılmadı: {line.text}")

    def _section(self, word, rest, number):
        order = SECTIONS.index(word)
        repeated = word in self.used and word != "Problem"
        misplaced = order < self.last
        self.used.add(word)
        self.last = max(self.last, order)
        if repeated:
            raise SyntaxFault("K103", f"'{word}' ikinci kez yazılmış; tek satırda birleştirin.")
        if misplaced:
            raise SyntaxFault("K103", f"'{word}' yanlış yerde. Sıra: {', '.join(SECTIONS)}.")
        if word == "Do":
            if rest:
                raise SyntaxFault("K104", "'Do' satırına başka bir şey yazılmaz; adımlar alt satırlara gelir.")
            return
        content(word, rest)
        if word == "Import":
            self.imports += names(rest, LOWER_NAME, number, "kütüphane adı")
        elif word == "When":
            self.when = _when(rest, number)
        elif word == "Use":
            self.uses += [self._resource(part, number) for part in Src.of(rest).split(",")]
        elif word == "Ask me":
            m = re.match(r"before[ \t]+", rest)
            if not m:
                raise SyntaxFault("K104", "Şöyle yazılır: Ask me before <effect>, ...")
            self.approvals += names(rest[m.end():], STEP_WORD, number, "etki adı")
        else:
            self.problems.append(self._problem(Src.of(rest), number))

    @staticmethod
    def _resource(src, number):
        if re.fullmatch(STEP_WORD, src.text):
            return ast.Resource("step", src.text, number)
        if not is_file_name(parse_name(src)):
            raise SyntaxFault("K107", f"'{src.text}' ne bir dosya adı ne de bir adım kelimesi; dosyayı uzantısıyla yazın.")
        return ast.Resource("file", parse_file(src), number)

    @staticmethod
    def _problem(src, number):
        m = re.fullmatch(r"(.+) is empty ?: ?skip and tell me", src.mask)
        if not m:
            raise SyntaxFault("K104", "Şöyle yazılır: Problem <column> is empty: skip and tell me")
        return ast.Problem(parse_name(src[:m.end(1)].strip()), number)


def _when(rest, number):
    """The `When` line (spec 4). Anything else is K113."""
    text = " ".join(rest.split())
    m = WHEN.fullmatch(text)
    if m and m["day"]:
        return ast.When("month", int(m["day"]), int(m["hour"]), int(m["minute"]), line=number)
    if m and (m["days"] in ("day", "weekday") or fold(m["days"]) in DAY_NAMES):
        return ast.When(fold(m["days"]), None, int(m["hour"]), int(m["minute"]), line=number)
    raise SyntaxFault("K113", f"When satırı anlaşılmadı: '{text}'. Geçerli biçimler: {', '.join(WHEN_FORMS)}.")
