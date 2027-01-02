"""Source slices and names (spec 1.4, 3.1, 3.2)."""
import re

from .ast import Every, Name, TableRef
from .errors import SyntaxFault

OPERATORS = ("is", "over", "under", "at least", "at most", "before", "after", "contains", "in", "from", "until")
RESERVED = {"is", "or", "and", "by", "to", "when", "otherwise", "with", "over", "under", "before", "after", "contains", "every",
            "in", "at", "as", "per", "from", "until"}
_OPAQUE = "\0"
_REGION = re.compile(r'"(?:[^"]|"")*"|(?:(?<=^)|(?<=[ \t,:({]))\[[^\]]*\]')


class Src:
    """Text plus a mask of equal length where quoted and bracketed regions are blanked out."""

    def __init__(self, text, mask, notes):
        self.text, self.mask, self.notes = text, mask, notes

    @classmethod
    def of(cls, raw):
        """Collapses whitespace outside opaque regions and builds the mask."""
        text, mask, position = [], [], 0

        def plain(part):
            part = re.sub(r"[ \t]+", " ", part)
            if '"' in part or re.search(r"(?:^|(?<=[ ,:({]))\[", part):
                raise SyntaxFault("K106", "A quote or a square bracket is not closed.")
            text.append(part)
            mask.append(part)
        for region in _REGION.finditer(raw):
            plain(raw[position:region.start()])
            text.append(region[0])
            mask.append(_OPAQUE * len(region[0]))
            position = region.end()
        plain(raw[position:])
        return cls("".join(text), "".join(mask), []).strip()

    def __getitem__(self, part):
        return Src(self.text[part], self.mask[part], self.notes)

    def __bool__(self):
        return bool(self.text)

    def strip(self):
        start = len(self.text) - len(self.text.lstrip(" \t"))
        return self[start:len(self.text.rstrip(" \t"))]

    def find(self, *words):
        """The leftmost whole word outside opaque regions, as a match, or None."""
        choice = "|".join(map(re.escape, words))
        return re.search(rf"(?<![^ ,:\0])(?:{choice})(?![^ ,:\0])", self.mask)

    def cut(self, match):
        return self[:match.start()].strip(), self[match.end():].strip()

    def split(self, separator):
        parts, position = [], 0
        for m in re.finditer(separator, self.mask):
            parts.append(self[position:m.start()].strip())
            position = m.end()
        return parts + [self[position:].strip()]

    @property
    def quoted(self):
        """The raw inside of the string if this is exactly one string, else None."""
        return self.text[1:-1] if re.fullmatch(r'"(?:[^"]|"")*"', self.text) else None


def parse_name(src):
    text = src.text
    if m := re.fullmatch(r"\[([^\]]*)\]", text):
        if not (name := m[1].strip()):
            raise SyntaxFault("K107", "The square brackets are empty.")
        return Name.of(name, bracketed=True)
    if not text:
        raise SyntaxFault("K107", "A name was expected here.")
    if '"' in text:
        raise SyntaxFault("K107", f"{text} cannot be a name; names are written without quotes.")
    word = next((w for w in text.split(" ") if w in RESERVED), None)
    if word or re.search(r"[,:\[\]{}]", text):
        what = f"the word '{word}'" if word else "a special sign"
        hint = (" If it is text or a pattern, write it in quotes." if "]" in text or "[" in text
                else f" If it is the name of a column, write [{text}].")
        raise SyntaxFault("K107", f"The name '{text}' contains {what}.{hint}")
    return Name.of(text)


def parse_columns(src):
    return [parse_name(part) for part in src.split(",")]


def is_file_name(name):
    return re.fullmatch(r".+\.[A-Za-z0-9]{1,5}", name) is not None


def _checked_path(name):
    if re.match(r"/|[A-Za-z]:", name) or "\\" in name or ".." in name.split("/"):
        raise SyntaxFault("K402", f"'{name}' cannot be used; the file must be in the task folder or a folder below it.")
    return name


def parse_file(src):
    name = parse_name(src)
    if not is_file_name(name):
        raise SyntaxFault("K107", f"'{name}' is not a file name; write it with its extension.")
    return _checked_path(name)


def parse_every(src):
    """`every .<extension> in <folder>`, or None if it does not begin with `every`."""
    if not re.match(r"every\b", src.mask):
        return None
    found = re.match(r"every \.([A-Za-z0-9]{1,5}) in ", src.mask)
    if not found:
        raise usage_fault("every .<extension> in <folder>")
    folder = _checked_path(parse_name(src[found.end():].strip()))
    if any(part in ("", ".") for part in folder.split("/")):
        raise SyntaxFault("K402", f"'{folder}' cannot be used; write the name of a folder below the folder of the task, "
                          "without / at its end.")
    return Every(found[1].lower(), folder)


def parse_given_name(src):
    name = parse_name(src)
    if "." in name:
        raise SyntaxFault("K107", f"'{name}' cannot be the given name; it has a dot.")
    return name


def parse_table(src):
    if is_file_name(parse_name(src)):
        file = parse_file(src)
        return TableRef("file", file, (file,))
    return TableRef("name", parse_given_name(src))


def no_rounding(src):
    """`, rounded to 2` outside `Add` would be read as a part of a name or a text."""
    if m := re.search(r", ?round(?:ed)? to\b.*", src.mask):
        raise SyntaxFault("K203", f"'{src.text[m.start():]}' is written only in Add. Round in a step of its own: "
                                  "Add <new-column>: <column>, rounded to 2")


def usage_fault(pattern):
    return SyntaxFault("K203", f"It is written like this: {pattern}")


def after(src, word, usage):
    """The rest of a line that must start with a fixed word."""
    rest = src[len(word):].strip()
    if not src.mask.startswith(word + " ") or not rest:
        raise usage_fault(usage)
    return rest


def cut_at_by(src, usage):
    found = src.find("by")
    left, right = src.cut(found) if found else (None, None)
    if not left or not right:
        raise usage_fault(usage)
    return left, right
