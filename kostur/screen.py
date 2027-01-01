"""The approval screen: what a person sees before one effect is asked about (spec 12.5)."""
from dataclasses import dataclass
from statistics import median
from typing import Any

from .effects import SendEffect, listing
from .history import address_of, same
from .values import render

UNUSUAL = 10  # times the median
SHOWN = 5  # warnings of one kind, and names in one warning


@dataclass(frozen=True)
class Value:
    """A number of a record beside the median of its column."""
    record: int
    column: Any
    value: Any
    usual: Any

    def times(self):
        return abs(self.value) / self.usual

    def distance(self):
        return abs(abs(self.value) - self.usual) / self.usual


def _values(records):
    """Every number of the records, sign ignored in the comparison; columns whose median is 0 tell nothing."""
    columns = {}
    for index, record in enumerate(records):
        for column, value in record.numbers:
            columns.setdefault(column, []).append((index, value))
    found = []
    for column, values in columns.items():
        usual = median(abs(value) for _, value in values)
        found += [Value(index, column, value, usual) for index, value in values] if usual else []
    return found


class Screen:
    """One effect, seen with the history of now. `fmt` is the Format of the task."""

    def __init__(self, effect, history, fmt):
        self.effect, self.fmt = effect, fmt
        self.records = effect.records(fmt)
        self.sends = isinstance(effect, SendEffect)
        self.values = _values(self.records)
        self.unusual = sorted((v for v in self.values if v.times() > UNUSUAL), key=Value.times, reverse=True)
        self.new = self._new(history) if self.sends and not effect.unclear else {}

    def _new(self, history):
        """{address: index of its first record} of the addresses this task never sent to."""
        found = {}
        for index, record in enumerate(self.records):
            address = address_of(record.fields)
            if history.last_sent_to(self.effect.identity.task, self.effect.identity.step, address) is None:
                found.setdefault(same(address), index)
        return found

    def text(self, head, remarks=()):
        """The whole screen without the question; `head` says what will happen and how many, `remarks` are warnings of the caller."""
        warnings = [*remarks, *self._warnings()]
        who = "Who is included" if self.sends else "What is included"
        lines = [head, ""]
        if warnings:
            lines += ["Look at this first:", *(f"- {warning}" for warning in warnings), ""]
        lines += [f"{who}:", *(f"- {sentence}" for sentence in self.effect.filters or ("Every row; no condition leaves a row out.",)), ""]
        return "\n".join(lines + self._example()).rstrip() + "\n"

    def everything(self):
        """Every record, for the answer `list`."""
        return "\n".join(self._listed(self.records)).rstrip() + "\n"

    def _listed(self, records):
        return listing({name: self._shown(value) for name, value in record.fields.items()} for record in records)

    def _warnings(self):
        return [*self._notices(), *self._new_addresses(), *_first(
            [f"'{v.column}' is {self._shown(v.value)} {self._where(v.record)}, more than {UNUSUAL} times the usual {self._shown(v.usual)}"
             for v in self.unusual], "more unusual values")]

    def _notices(self):
        kinds = {}
        for code, message in self.effect.warnings:
            kinds.setdefault(code, []).append(message)
        return [line for messages in kinds.values() for line in _first(messages, "more like this")]

    def _new_addresses(self):
        if not self.new:
            return []
        total = len({same(address_of(record.fields)) for record in self.records})
        names = [self._shown(address_of(self.records[index].fields)) for index in self.new.values()]
        named = ", ".join(names[:SHOWN]) + (f" and {len(names) - SHOWN} more" if len(names) > SHOWN else "")
        count = f"{len(names)} of {total}" if total > 1 else "The only"
        return [f"{count} address{'es' if total > 1 else ''} never got anything from this task before: {named}"]

    def _example(self):
        index, why = self._chosen()
        total = len(self.records)
        if not total:
            return ["No rows, only the column names."]
        title = "The only one:" if total == 1 else f"One of the {total}, {why}:"
        return [title, *self._listed([self.records[index]])]

    def _chosen(self):
        """(index, why) of the record that is most worth reading."""
        if self.unusual:
            return self.unusual[0].record, f"the most unusual: {self._beside(self.unusual[0])}"
        if self.new and len(self.new) < len({same(address_of(record.fields)) for record in self.records}):
            return min(self.new.values()), "the most unusual: its address never got anything from this task before"
        furthest = max(self.values, key=Value.distance, default=None)
        if furthest and furthest.distance():
            return furthest.record, f"the most unusual: {self._beside(furthest)}"
        sizes = [sum(len(str(value)) for value in record.fields.values()) for record in self.records]
        if len(set(sizes)) > 1:
            return sizes.index(max(sizes)), "the longest"
        return 0, "the first; none of them stands out"

    def _beside(self, value):
        return f"its '{value.column}' is {self._shown(value.value)}, the usual is {self._shown(value.usual)}"

    def _where(self, index):
        return f"for {self._shown(address_of(self.records[index].fields))}" if self.sends else f"in row {index + 1}"

    def _shown(self, value):
        return render(value, self.fmt)


def _first(lines, more):
    return lines[:SHOWN] + ([f"... and {len(lines) - SHOWN} {more}"] if len(lines) > SHOWN else [])
