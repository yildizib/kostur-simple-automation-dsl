"""The verbs and patterns of the language, read from the grammar of `spec.md` (4), and the texts that must show every one of them."""
import re
import textwrap
from collections import namedtuple
from functools import cache
from itertools import product

from tests.spec_tables import ROOT, SPEC

GUIDE = "docs/skills/writing-kostur-tasks/SKILL.md"
NOT_A_VALUE = r"(?!(?:empty|not|any of|none of)\b)"
PLACES = {"positive-integer": r"(?:\d+|<n>)", "integer": r"(?:\d+|<n>)", "bracketed-name": r"\[.+?\]"}
ON_A_NEW_LINE = ("definition", "do", "native-job", "file-job", "step", "format-field", "parameter")
TOKEN = re.compile(r'\s*("[^"]*"|\(\*.*?\*\)|[a-z][a-z-]*|[][(){}|,])', re.S)


class Form(namedtuple("Form", "words")):
    """One way to write something: its fixed words, and the names of what stands between them."""

    @property
    def text(self):
        return " ".join(word.strip('"') if word[0] == '"' else f"<{word}>" for word in self.words)

    def found_in(self, text):
        """A name or a value is on the line of the word before it; only what is in `ON_A_NEW_LINE` or begins with a word may be below it."""
        pattern = "".join((r"\s*" if word[0] == '"' or word in ON_A_NEW_LINE else " *") + self._pattern(word) for word in self.words)
        return re.search(pattern, text) is not None

    @staticmethod
    def _pattern(word):
        if word[0] != '"':
            return PLACES.get(word, NOT_A_VALUE + r"\S.*?")
        word = re.escape(word[1:-1])
        if word in (r"\+", r"\-", r"\*", "/"):
            return rf"(?<=\s){word}\s"
        return (r"(?<![\w-])" if word[0].isalpha() else "") + word + (r"(?![\w-])" if word[-1].isalpha() else "")


NUMBERED = Form(('"Keep"', "positive-integer"))  # `Keep 3 highest`: a number alone is no form, so it is named here


@cache
def rules(spec=SPEC):
    """The rules of a task (4) and those of a library (16.1)."""
    grammar = "\n".join(re.findall(r"```ebnf\n(.*?)```", spec, re.S))
    return dict(re.findall(r'^([a-z-]+) += ((?:"[^"]*"|[^;"])*);', grammar, re.M))


def forms(spec=SPEC, start="step"):
    """Every form of every rule that `start` can use. What is optional or repeated counts as a form of its own."""
    found, waiting, seen = {NUMBERED: None} if start == "step" else {}, [start], set()
    while waiting:
        rule = waiting.pop(0)
        if rule in seen or rule not in rules(spec):
            continue
        seen.add(rule)
        tokens = [t for t in TOKEN.findall(rules(spec)[rule]) if not t.startswith("(*")]
        extra = []
        for words in [*_alternatives(tokens, extra), *extra]:
            waiting += [word for word in words if word[0] != '"']
            if any(word[0] == '"' for word in words):
                found[Form(words)] = None
    return list(found)


def _alternatives(tokens, extra):
    """The ways to read the tokens up to the closing bracket; the content of `[ ]` and `{ }` goes to `extra`."""
    ways, current = [], [()]
    while tokens and tokens[0] not in ")]}":
        token = tokens.pop(0)
        if token == "|":
            ways, current = ways + current, [()]
        elif token in "[{":
            extra += _alternatives(tokens, extra)
            tokens.pop(0)
        elif token == "(":
            inner = _alternatives(tokens, extra)
            tokens.pop(0)
            current = [a + b for a, b in product(current, inner)]
        elif token != ",":
            current = [way + (token,) for way in current]
    return [way for way in ways + current if way]


def code_in(text):
    """What a document shows as code: the blocks and the words between backticks, one on each line."""
    blocks = re.findall(r"```.*?\n(.*?)```", text, re.S)
    return "\n".join(blocks + re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", text, flags=re.S)))


def steps_in(folder):
    """The steps of the sample tasks without their comments and the content of their texts."""
    lines = [line for path in sorted((ROOT / "samples" / folder).rglob("*.task")) for line in _steps(path.read_text("utf-8"))]
    return re.sub(r'"[^"\n]*"', '""', "\n".join(lines))


def _steps(text):
    return [line for line in text.split("\nDo\n")[1].splitlines() if not line.strip().startswith("#")]


def texts():
    return {"verbs.md": code_in((ROOT / "docs/language/verbs.md").read_text("utf-8")),
            "the AI guide": code_in((ROOT / GUIDE).read_text("utf-8")),
            "samples/en": steps_in("en"), "samples/tr": steps_in("tr")}


def examples_in(path):
    """The steps that a document shows: its blocks of steps, and the lines between backticks that begin with a verb."""
    text = (ROOT / path).read_text("utf-8")
    shown = [re.sub(r"^(?=\S)", "  ", textwrap.dedent(block), flags=re.M) for block in re.findall(r"^```\n(.*?)^```", text, re.M | re.S)]
    shown += [f"  {code}" for code in re.findall(r"`([^`\n]+)`", re.sub(r"^```.*?^```", "", text, flags=re.M | re.S))]
    verbs = {form.words[0].strip('"') for form in forms() if form.words[0][1:2].isupper()}
    names = (*verbs, "Call it")  # the verb alone is its name, not an example
    return [steps for steps in shown if steps.split()[0] in verbs and steps.strip() not in names
            and not steps.lstrip().startswith("Send without asking") and not re.search(r"<|\.\.\.", steps)]


def missing(shown, start="step"):
    """Each form that a text does not show, with the name of the text."""
    return [f"{form.text}: not in {name}" for form in forms(start=start) for name, text in shown.items() if not form.found_in(text)]


def files_in(folder, kind):
    """The whole sample files of a kind without their comments."""
    found = sorted((ROOT / folder).rglob(f"*.{kind}"))
    return "\n".join(line for path in found for line in path.read_text("utf-8").splitlines() if not line.strip().startswith("#"))


def head_texts():
    """The texts that must show every form of `Use`. `Open every` has words of `Use` too, so its lines do not count."""
    shown = {"overview.md": code_in((ROOT / "docs/language/overview.md").read_text("utf-8")),
             "the AI guide": code_in((ROOT / GUIDE).read_text("utf-8")),
             "samples/en": files_in("samples/en", "task"), "samples/tr": files_in("samples/tr", "task")}
    return {name: "\n".join(re.findall(r"^ *(?!Open |\s).*$", text, re.M)) for name, text in shown.items()}


def library_texts():
    """The texts that must show every form of a library. Only the standard libraries have drivers, so they count as samples."""
    standard = files_in("libs", "lib")
    return {"libraries.md": code_in((ROOT / "docs/language/libraries.md").read_text("utf-8")),
            "the AI guide": code_in((ROOT / GUIDE).read_text("utf-8")),
            "samples/en": files_in("samples/en", "lib") + "\n" + standard, "samples/tr": files_in("samples/tr", "lib") + "\n" + standard}


def missing_in_libraries(shown):
    """Like `missing`, for what only a library has. A type counts behind the name of a parameter, in a document also alone.

    No sample has a parameter of every type, because such a library would serve no one; the documents list them all.
    """
    steps, types = forms(), re.findall(r'"(.*?)"', rules()["type"])
    found = [f"{form.text}: not in {name}" for form in forms(start="library") if form not in steps and form.text not in types
             for name, text in shown.items() if not form.found_in(text)]
    return found + [f"<field-name> {kind}: not in {name}" for kind in types for name, text in shown.items()
                    if not name.startswith("samples") and not re.search(rf"^(?: +[\w-]+ +)?{kind}$", text, re.M)]
