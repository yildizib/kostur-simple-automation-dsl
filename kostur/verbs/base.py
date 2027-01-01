"""The contract of a core verb."""


class Verb:
    """One core verb: how it is written, checked, run and explained.

    parse(src, line) -> node; src is the rest of the line after the verb
    check(step, schema, ctx) -> Schema; raises Fault
    run(step, table, ctx) -> Table; must not touch the outside world, effects go to ctx.effects
    explain(step) -> one English sentence
    """
    name = usage = ""
    node = None
    needs_rest = True

    def parse(self, src, line):
        raise NotImplementedError

    def check(self, step, schema, ctx):
        raise NotImplementedError

    def run(self, step, table, ctx):
        raise NotImplementedError

    def explain(self, step):
        raise NotImplementedError


def check_columns(columns, schema, what="Column"):
    """Every column exists and is listed once."""
    from ..errors import Fault
    for index, column in enumerate(columns):
        schema.type(column)
        if column in columns[:index]:
            raise Fault("K308", f"{what} listesinde '{column}' iki kez var.")
