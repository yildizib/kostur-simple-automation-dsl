"""A task after its words are bound to library definitions."""
from dataclasses import dataclass
from typing import Any

from .ast import OwnName, Step


@dataclass(frozen=True)
class Group(Step):
    """A call of a step with a `Do` body, expanded in place (spec 16.5)."""
    word: str
    file: str
    steps: tuple
    columns: tuple = ()
    new_columns: tuple = ()

    def own(self, columns):
        """The columns that the step made for itself; they end with it."""
        return {c for c in columns if isinstance(c, OwnName) and c.owner == self.word}


@dataclass(frozen=True)
class Calculate(Step):
    word: str
    driver: Any
    types: dict
    values: dict  # parameter -> expression, or raw text for a pattern
    target: str
    result: str


@dataclass(frozen=True)
class Send(Step):
    word: str
    driver: Any
    types: dict
    values: dict
    once_per: str | None
    every_days: int | None


@dataclass(frozen=True)
class Program:
    task: Any
    steps: tuple
    file_types: dict  # extension -> (FileDef, reader Driver, writer Driver)
    fmt: Any


def walk(steps, frames=()):
    """Every step with the frames it is inside, bodies included."""
    for step in steps:
        yield step, frames
        if isinstance(step, Group):
            yield from walk(step.steps, frames + ((step.file, step.line),))
