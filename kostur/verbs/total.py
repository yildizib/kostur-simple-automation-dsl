from decimal import Decimal
from functools import reduce

from .. import ast
from ..empty import are_empty, count_rows, places
from ..errors import Fault
from ..schema import EMPTY, NUMBER, TYPE_NAMES, UNKNOWN
from ..values import NUMBERS
from .base import Verb
from .groups import check_grouped, each, grouped, left, parse_grouped


class Total(Verb):
    name, usage, node = "Total", "Total <column> by <column>, ... as <new-column>  or  Total <column> as <new-column>", ast.Total
    what, done = "total", "totalled"

    def parse(self, src, line):
        return self.node(*parse_grouped(src, self), line=line)

    def check(self, step, schema, ctx):
        kind = schema.unmixed(step.column)
        if kind not in (NUMBER, EMPTY, UNKNOWN):
            raise Fault("K303", f"The column '{step.column}' is {TYPE_NAMES[kind]}; only numbers can be {self.done}.")
        if step.column in step.groups:
            raise Fault("K308", f"'{step.column}' is both {self.done} and grouped.")
        check_grouped(step.groups, step.name, schema)
        return schema.only(step.groups).adding(step.name, NUMBER)

    def run(self, step, table, ctx):
        self._notice_empty(step, [row for row in table.rows if row.values[step.column] is None], ctx)
        return grouped(table, step.groups, step.name,
                       lambda members: self.of([m.values[step.column] for m in members if m.values[step.column] is not None]))

    @staticmethod
    def of(numbers):
        return reduce(NUMBERS.add, numbers, Decimal(0))

    def _notice_empty(self, step, rows, ctx):
        if not rows:
            return
        message = (f"{count_rows(rows, was=True)} left out of the {self.what} '{step.name}' "
                   f"because {are_empty([step.column])}: {places(rows)}.")
        if not ctx.report.frames:
            message += f" If an empty cell means 0, write this line first: Fill {step.column.written} with 0"
        ctx.add("B11", message)

    def explain(self, step, today):
        return f"{each(step.groups)}, the {self.what} of '{step.column}' is written to the column '{step.name}'; {left(step.groups)}."
