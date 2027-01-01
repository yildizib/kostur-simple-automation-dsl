from .. import ast
from ..empty import notice_filtered
from ..evaluate import check_condition, explain_condition, holds
from ..expr import parse_condition
from .base import Verb


class Keep(Verb):
    name, usage, node, keeps = "Keep", "Keep <condition>", ast.Keep, True

    def parse(self, src, line):
        return self.node(parse_condition(src), line=line)

    def check(self, step, schema, ctx):
        check_condition(step.condition, schema)
        return schema

    def run(self, step, table, ctx):
        notice_filtered(step, table.rows, ctx, self.keeps)
        return table.with_rows(row for row in table.rows if holds(step.condition, row, ctx) == self.keeps)

    def explain(self, step, today):
        return f"Only these rows remain: {explain_condition(step.condition, today)}."


class Remove(Keep):
    name, usage, node, keeps = "Remove", "Remove <condition>", ast.Remove, False

    def explain(self, step, today):
        return f"These rows are removed: {explain_condition(step.condition, today)}."
