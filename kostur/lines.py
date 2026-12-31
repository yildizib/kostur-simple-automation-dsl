"""Lines, line diagnostics and section helpers (spec 1, 2)."""
import re
import unicodedata
from dataclasses import dataclass

from . import ast
from .errors import Diagnostic, SyntaxFault
from .text import Src

SECTIONS = ("Import", "When", "Use", "Do", "Ask me", "Problem")
LIBRARY_ONLY = ("Library", "Step", "File", "Format", "Native")
STEP_WORD = r"[A-Z][A-Za-z]*"
LOWER_NAME = r"[a-z][a-z0-9-]*"


@dataclass(frozen=True)
class Line:
    number: int
    indented: bool
    text: str


def read_lines(data):
    if isinstance(data, bytes):
        try:
            data = data.decode("utf-8")
        except UnicodeDecodeError:
            raise SyntaxFault("K101", "Dosya UTF-8 değil; düzenleyicide UTF-8 olarak kaydedin.") from None
    data = unicodedata.normalize("NFC", data.removeprefix("\ufeff"))
    found = []
    for number, raw in enumerate(data.split("\n"), 1):
        raw = raw.removesuffix("\r")
        text = raw.strip(" \t")
        if text and not text.startswith("#"):
            found.append(Line(number, raw[0] in " \t", text))
    return found


class LineReport:
    """Collects diagnostics; at most one syntax error per line."""

    def __init__(self, file, library=False):
        self.file, self.library = file, library
        self.found, self.lines = [], set()

    def add(self, line, code, message, always=False):
        if code[0] == "K":
            if line in self.lines and not always:
                return
            self.lines.add(line)
        self.found.append(self.diagnostic(line, code, message))

    def diagnostic(self, line, code, message):
        if self.library and code[0] == "K" and not code.startswith("K6"):
            code, message = "K602", f"{message} ({code})"
        return Diagnostic(line, code, message)

    def fault(self, line, fault):
        self.add(line, fault.code, fault.message)

    def notes(self, line, src):
        for code, message in src.notes:
            self.add(line, code, message)

    def sorted(self):
        return sorted(self.found)


def head_of(line, words):
    """(word, rest) if the line starts with one of the words, else None."""
    choice = "|".join(re.escape(w).replace(r"\ ", r"[ \t]+") for w in words)
    m = re.match(rf"({choice})(?:[ \t]+|$)", line.text)
    return (re.sub(r"[ \t]+", " ", m[1]), line.text[m.end():]) if m else None


def names(rest, pattern, line, what):
    found = []
    for part in Src.of(rest).split(","):
        if not re.fullmatch(pattern, part.text):
            raise SyntaxFault("K107", f"'{part.text}' geçerli bir {what} değil.")
        found.append(ast.Reference(part.text, line))
    return found


def content(word, rest):
    if not rest:
        raise SyntaxFault("K104", f"'{word}' satırının devamı eksik.")
    return rest
