"""Source slices and names (spec 1.4, 3.1, 3.2)."""
import re

from .ast import Name, TableRef
from .errors import SyntaxFault

OPERATORS = ("is", "over", "under", "before", "after", "contains")
RESERVED = {"is", "or", "by", "to", "when", "otherwise", "with", "over", "under", "before", "after", "contains", "every"}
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
                raise SyntaxFault("K106", "Tırnak ya da köşeli parantez kapanmamış.")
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
            raise SyntaxFault("K107", "Köşeli parantezin içi boş.")
        return Name.of(name, bracketed=True)
    if not text:
        raise SyntaxFault("K107", "Burada bir ad bekleniyordu.")
    if '"' in text:
        raise SyntaxFault("K107", f"{text} bir ad olamaz; adlar tırnaksız yazılır.")
    word = next((w for w in text.split(" ") if w in RESERVED), None)
    if word or re.search(r"[,:\[\]{}]", text):
        what = f"'{word}' kelimesi" if word else "özel bir işaret"
        hint = " Metin ya da desense tırnak içine yazın." if "]" in text or "[" in text else f" Sütunun adı buysa [{text}] yazın."
        raise SyntaxFault("K107", f"'{text}' adının içinde {what} var.{hint}")
    return Name.of(text)


def parse_columns(src):
    return [parse_name(part) for part in src.split(",")]


def is_file_name(name):
    return re.fullmatch(r".+\.[A-Za-z0-9]{1,5}", name) is not None


def _checked_path(name):
    if re.match(r"/|[A-Za-z]:", name) or "\\" in name or ".." in name.split("/"):
        raise SyntaxFault("K402", f"'{name}' kullanılamaz; dosya görev klasöründe ya da alt klasöründe olmalı.")
    return name


def parse_file(src):
    name = parse_name(src)
    if not is_file_name(name):
        raise SyntaxFault("K107", f"'{name}' bir dosya adı değil; uzantısıyla yazın.")
    return _checked_path(name)


def parse_given_name(src):
    name = parse_name(src)
    if "." in name:
        raise SyntaxFault("K107", f"'{name}' verilen ad olamaz; içinde nokta var.")
    return name


def parse_table(src):
    if is_file_name(parse_name(src)):
        return TableRef("file", parse_file(src))
    return TableRef("name", parse_given_name(src))


def usage_fault(pattern):
    return SyntaxFault("K203", f"Şöyle yazılır: {pattern}")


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
