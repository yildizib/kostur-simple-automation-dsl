"""Lines, line diagnostics and section helpers (spec 1, 2)."""
import re
import unicodedata
from dataclasses import dataclass

from . import ast
from .errors import Diagnostic, SyntaxFault
from .text import RESERVED, Src

SECTIONS = ("Import", "When", "Use", "Do", "Ask me", "Send without asking")
LIBRARY_ONLY = ("Library", "Step", "File", "Channel", "Format", "Native")
STEP_WORD = r"[A-Z][A-Za-z]*"
LOWER_NAME = r"[a-z][a-z0-9-]*"
SENDING = rf"Send {LOWER_NAME}"  # the word of a step that sends through a channel
DRAFTING = rf"Draft {LOWER_NAME}"  # the same for a step that only shows what would be sent

IF_EMPTY = {"skip and tell me": "skip", "stop": "stop"}  # what may follow `if empty` (spec 13.2)
SKIP_LINE = "if empty  skip and tell me"


def no_problem():
    """`Problem` was a section of 0.1.0."""
    return SyntaxFault("K104", f"'Problem' no longer exists. Write this as a line under 'Send <channel>' or 'Draft <channel>' instead, "
                               f"next to its fields:  {SKIP_LINE}")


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
            raise SyntaxFault("K101", "The file is not UTF-8; save it as UTF-8 in your editor.") from None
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


def parameter_name(column):
    """A name that a parameter for this column could have: `odendi` for `\u00d6dendi`."""
    plain = unicodedata.normalize("NFKD", column.lower().replace("\u0131", "i"))
    name = re.sub(r"[^a-z0-9]+", "-", "".join(c for c in plain if not unicodedata.combining(c))).strip("-")
    if not re.fullmatch(LOWER_NAME, name):
        return "name"
    return f"{name}-column" if name in RESERVED | {"yes", "no", "evet", "today"} else name


def refuse_draft(text, word):
    if re.fullmatch(DRAFTING, text):
        raise SyntaxFault("K203", f"'{text}' sends nothing, so it needs no permission. Delete it from the {word} line.")


def names(rest, pattern, line, what, word=""):
    found = []
    for part in Src.of(rest).split(","):
        refuse_draft(part.text, word)
        if not re.fullmatch(pattern, part.text):
            raise SyntaxFault("K107", f"'{part.text}' is not a valid {what}.")
        found.append(ast.Reference(part.text, line))
    return found


def content(word, rest):
    if not rest:
        raise SyntaxFault("K104", f"The line '{word}' is not finished.")
    return rest
