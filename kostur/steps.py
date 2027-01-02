"""Reads the step lines of a `Do` block (spec 2, 4)."""
import re
from dataclasses import dataclass, field, replace

from . import ast
from .errors import SyntaxFault
from .expr import parse_condition, parse_expression, parse_result
from .lines import IF_EMPTY, LIBRARY_ONLY, LOWER_NAME, SECTIONS, STEP_WORD, head_of, no_problem
from .text import Src, after, no_rounding, parse_file, parse_name, usage_fault
from .verbs import CORE_VERBS
from .verbs.summarize import no_lines, parse_summary


def _repeat(src, name):
    """(column, days, True if `every time`) of a library step's own line."""
    usage = f"{name} once per <column> every <n> days; the fields are written indented on the lines below"
    if not src:
        return None, None, False
    if src.mask == "every time":
        return None, None, True
    rest = after(src, "once per", usage)
    every = rest.find("every")
    if not every:
        return parse_name(rest), None, False
    column, interval = rest.cut(every)
    m = re.fullmatch(r"([0-9]{1,6}) days", interval.text)
    if not m or not int(m[1]):
        raise usage_fault(usage)
    return parse_name(column), int(m[1]), False


def _channel(verb, src):
    """`Send <channel>` or `Draft <channel>` is the word of the step; the rest of the line follows it."""
    m = re.match(r"\S*", src.mask)
    if not re.fullmatch(LOWER_NAME, m[0]):
        rest = "once per <column>" if verb == "Send" else "as <file>"
        raise SyntaxFault("K203", f"It is written like this: {verb} <channel> {rest}; the channel is one word in lowercase letters")
    return f"{verb} {m[0]}", src[m.end():].strip()


def _draft_file(src, word):
    """The file of `Draft <channel> as <file>`, or None."""
    if not src:
        return None
    if m := re.match("once per|every time", src.mask):
        raise SyntaxFault("K203", f"A draft counts as sent to nobody, so it has no '{m[0]}'. Write only: {word}")
    return parse_file(after(src, "as", f"{word}  or  {word} as <file>; the fields are written indented on the lines below"))


def only_when_sending():
    return SyntaxFault("K203", "'if empty' is written only under 'Send <channel>' or 'Draft <channel>'. "
                               "For other steps, leave the rows out first: Remove <column> is empty")


_RESULT = '"<template>"'


def _is_case(text):
    """`paid when ...` without its quotes."""
    return re.match(r"[^\W\d_]", text) and text[0].islower() and re.search(r" (?:when |otherwise$)", text)


@dataclass
class _Block:
    """A step whose indented lines are still being read."""
    kind: str  # "choose" | "summarize" | "word" | "skip"
    index: int
    line: int
    node: object = None
    items: list = field(default_factory=list)
    default: object = None
    broken: bool = False


class StepReader:
    def __init__(self, report):
        self.report, self.steps, self.block, self.seen = report, [], None, False

    def feed(self, line):
        self.seen = True
        first = line.text[0]
        kind = "case" if re.match(r'"|-?[0-9]', line.text) else "field" if first.islower() else "step"
        try:
            if kind == "step":
                self._close()
                self._step(line)
            elif self.block and self.block.kind == "skip":
                pass
            elif self.block and self.block.kind == "choose" and (kind == "case" or _is_case(line.text)):
                self._case(line)
            elif re.match(r"if[ \t]+empty\b", line.text):
                self._if_empty(line)
            elif kind == "field" and self.block and self.block.kind == "summarize":
                src = Src.of(line.text)
                no_rounding(src)
                self.block.items.append(parse_summary(src, line.number))
                self.report.notes(line.number, src)
            elif kind == "field" and self.block and self.block.kind == "word":
                self._field(line)
            else:
                self._close()
                raise self._orphan(line, kind)
        except SyntaxFault as fault:
            self.report.fault(line.number, fault)
            if self.block:
                self.block.broken = True

    def _if_empty(self, line):
        block = self.block
        if not block or block.kind != "word":
            raise only_when_sending()
        words = line.text.split()
        rule = IF_EMPTY.get(" ".join(words[2:])) if words[1] == "empty" else None
        if rule is None:
            raise SyntaxFault("K203", "It is written like this: if empty  skip and tell me  or  if empty  stop")
        if block.node.if_empty:
            raise SyntaxFault("K207", "'if empty' is written twice.")
        block.node = replace(block.node, if_empty=rule)

    def finish(self):
        self._close()
        return tuple(self.steps)

    def _orphan(self, line, kind):
        word = line.text.split()[0].capitalize()
        if kind == "field" and word in CORE_VERBS:
            return SyntaxFault("K104", f"A step starts with a capital letter: write '{word}'.")
        owner = "Choose" if kind == "case" else "Summarize or a library step"
        return SyntaxFault("K104", f"This line can only be under {owner}: {line.text}")

    def _step(self, line):
        m = re.match(rf"({STEP_WORD})(?:[ \t]+|$)", line.text)
        try:
            if not m:
                raise SyntaxFault("K104", f"This line is not understood: {line.text}")
            if m[1] == "Problem":
                raise no_problem()
            if m[1] in LIBRARY_ONLY:
                raise SyntaxFault("K202", f"'{m[1]}' is used only in a .lib file.")
            if head := head_of(line, SECTIONS):
                raise SyntaxFault("K104", f"'{head[0]}' starts the line, without indentation.")
            src = Src.of(line.text[m.end():])
            if m[1] != "Add":
                no_rounding(src)
            self._verb(m[1], src, line.number)
            self.report.notes(line.number, src)
        except SyntaxFault:
            # The lines below belong to the bad step; do not report them as well.
            self.block = _Block("skip", len(self.steps), line.number)
            self.steps.append(ast.Invalid(line=line.number))
            raise

    def _verb(self, word, src, number):
        if word == "Choose":
            if not src:
                raise usage_fault(CORE_VERBS[word].usage)
            name = parse_name(src)
            self.block = _Block("choose", len(self.steps), number, name)
            self.steps.append(ast.Invalid(line=number))
        elif word in CORE_VERBS:
            verb = CORE_VERBS[word]
            if not src and verb.needs_rest:
                raise usage_fault(verb.usage)
            node = verb.parse(src, number)
            if word == "Summarize":
                self.block = _Block("summarize", len(self.steps), number, node)
                node = ast.Invalid(line=number)
            self.steps.append(node)
        else:
            drafting = word == "Draft"
            if word in ("Send", "Draft"):
                word, src = _channel(word, src)
            once_per = every_days = file = fault = None
            every_time = False
            try:
                if drafting:
                    file = _draft_file(src, word)
                else:
                    once_per, every_days, every_time = _repeat(src, word)
            except SyntaxFault as found:
                fault = self.report.diagnostic(number, found.code, found.message)
            node = ast.Word(word, (), once_per, every_days, fault, file=file, every_time=every_time, line=number)
            self.block = _Block("word", len(self.steps), number, node)
            self.steps.append(node)

    def _case(self, line):
        block, src = self.block, Src.of(line.text)
        no_rounding(src)
        usage = usage_fault(f'{_RESULT} when <condition>  or  {_RESULT} otherwise')
        found = src.find("when", "otherwise")
        if not found:
            raise usage
        left, rest = src.cut(found)
        result = parse_result(left)
        if block.default is not None:
            raise SyntaxFault("K205", "The 'otherwise' line is written once, at the end.")
        if found[0] == "otherwise":
            if rest:
                raise usage
            block.default = result
        else:
            block.items.append((result, parse_condition(rest)))
        self.report.notes(line.number, src)

    def _field(self, line):
        m = re.match(rf"({LOWER_NAME})(?:[ \t]+|$)", line.text)
        if not m:
            raise SyntaxFault("K107", f"A field name is written in lowercase ASCII letters: {line.text}")
        src = Src.of(line.text[m.end():])
        if not src:
            raise SyntaxFault("K203", f"The value of the field '{m[1]}' is missing.")
        no_rounding(src)
        if src.text.startswith('"') and src.quoted is None:
            raise SyntaxFault("K203", f"There is extra text next to the quoted text: {src.text}")
        value = parse_expression(src) if src.quoted is None else ast.Quoted(src.quoted)
        self.block.items.append(ast.Arg(m[1], value, src.text, line.number))
        self.report.notes(line.number, src)

    def _close(self):
        block, self.block = self.block, None
        if not block or block.kind == "skip":
            return
        if block.kind == "word":
            self.steps[block.index] = replace(block.node, args=tuple(block.items), broken=block.broken)
        elif block.broken:
            return
        elif block.kind == "summarize":
            if block.items:
                self.steps[block.index] = replace(block.node, lines=tuple(block.items))
            else:
                self.report.fault(block.line, no_lines())
        else:
            if block.default is None:
                self.report.add(block.line, "K205", f"The last line of a Choose step must be {_RESULT} otherwise.")
            else:
                self.steps[block.index] = ast.Choose(block.node, tuple(block.items), block.default, line=block.line)
