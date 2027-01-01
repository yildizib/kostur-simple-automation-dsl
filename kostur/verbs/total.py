from .. import ast
from ..empty import notice_left_out
from ..schema import NUMBER
from .base import Verb
from .groups import average_of, check_added, check_grouped, each, filled, grouped, parse_grouped, total_of, what_is_left


class Total(Verb):
    name, usage, node = "Total", "Total <column> by <column>, ... as <new-column>  or  Total <column> as <new-column>", ast.Total
    what, value_of = "total", staticmethod(total_of)

    def parse(self, src, line):
        return self.node(*parse_grouped(src, self), line=line)

    def check(self, step, schema, ctx):
        check_added(self.what, step.column, step.groups, schema)
        check_grouped(step.groups, step.name, schema)
        return schema.only(step.groups).adding(step.name, NUMBER)

    def run(self, step, table, ctx):
        notice_left_out(self.what, step, table.rows, ctx)
        return grouped(table, step.groups, {step.name: filled(step.column, self.value_of)})

    def explain(self, step, today):
        return (f"{each(step.groups)}, the {self.what} of '{step.column}' is written to the column '{step.name}'; "
                f"{what_is_left(step.groups)}.")


class Average(Total):
    name, usage, node = "Average", Total.usage.replace("Total", "Average"), ast.Average
    what, value_of = "average", staticmethod(average_of)
