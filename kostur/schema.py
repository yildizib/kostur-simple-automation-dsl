"""Column types while checking (spec 6.2, 10.3)."""
import difflib

from .errors import Fault
from .values import Kind, fold

NUMBER, DATE, BOOL, TEXT, EMPTY = (k.value for k in (Kind.NUMBER, Kind.DATE, Kind.BOOL, Kind.TEXT, Kind.EMPTY))
MIXED, UNKNOWN = "mixed", "unknown"
TYPE_NAMES = {NUMBER: "number", DATE: "date", BOOL: "yes/no", TEXT: "text", EMPTY: "empty", MIXED: "mixed", UNKNOWN: "unknown"}


class Schema:
    """Ordered columns with types. `known` is False after an error; then every column is accepted."""

    def __init__(self, types=(), known=True, examples=None):
        self.types, self.known, self.examples = dict(types), known, examples or {}

    @classmethod
    def unknown(cls):
        return cls(known=False)

    def __contains__(self, column):
        return column in self.types

    def __eq__(self, other):
        return isinstance(other, Schema) and (list(self.types.items()), self.known) == (list(other.types.items()), other.known)

    def type(self, column):
        """The type of an existing column, or a K301 fault."""
        if column in self.types:
            return self.types[column]
        if not self.known:
            return UNKNOWN
        raise Fault("K301", self._missing(column), column)

    def _missing(self, column):
        by_fold = {fold(c): c for c in self.types}
        near = by_fold.get(fold(column)) or next(
            (by_fold[c] for c in difflib.get_close_matches(fold(column), by_fold, 1, 0.6)), None)
        hint = f" Did you mean '{near}'?" if near else ""
        return f"There is no column '{column}'.{hint} The columns are: {', '.join(self.types) or 'no columns'}."

    def unmixed(self, column):
        kind = self.type(column)
        if kind == MIXED:
            raise Fault("K304", f"The column '{column}' has values of different types: {self.examples.get(column, 'mixed')}.")
        return kind

    def must_be_new(self, column):
        if column in self.types:
            raise Fault("K307", f"The column '{column}' already exists; give it another name.")

    def adding(self, column, kind):
        examples = {k: v for k, v in self.examples.items() if k != column}
        return Schema({**self.types, column: kind}, self.known, examples)

    def without(self, columns):
        return Schema({c: t for c, t in self.types.items() if c not in columns}, self.known, self.examples)

    def only(self, columns):
        return Schema({c: self.types.get(c, UNKNOWN) for c in columns}, True, self.examples)
