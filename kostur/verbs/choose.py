from .. import ast
from ..empty import notice_chosen, notice_not_calculated
from ..evaluate import check_condition, check_expression, describe, evaluate, explain_condition, holds
from ..schema import TEXT, UNKNOWN
from .add import add_column
from .base import Verb


class Choose(Verb):
    """Its case lines are collected by the step reader, which builds the node."""
    name, usage, node = "Choose", "Choose <new-column>", ast.Choose

    def check(self, step, schema, ctx):
        schema.must_be_new(step.name)

        def cases():
            for template, condition in step.cases:
                check_condition(condition, schema)
                check_expression(template, schema)
            check_expression(step.default, schema)
            return TEXT
        return schema.adding(step.name, ctx.attempt(cases, UNKNOWN))

    def run(self, step, table, ctx):
        def chosen(row):
            return next((t for t, condition in step.cases if holds(condition, row, ctx)), step.default)
        notice_chosen(step, table.rows, ctx)
        notice_not_calculated(step.name, chosen, table.rows, ctx)
        return add_column(table, step.name, lambda row: evaluate(chosen(row), row, ctx))

    def explain(self, step, today):
        cases = "; ".join(f"{explain_condition(c, today)} then {describe(t)}" for t, c in step.cases)
        return f"The column '{step.name}' is chosen: {cases + '; ' if cases else ''}if none applies, {describe(step.default)}."
