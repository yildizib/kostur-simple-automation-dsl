from .. import ast
from ..errors import Fault
from ..text import after, parse_given_name
from .base import Verb


class Call(Verb):
    name, usage, node = "Call", "Call it <given-name>", ast.Call

    def parse(self, src, line):
        return ast.Call(parse_given_name(after(src, "it", self.usage)), line=line)

    def check(self, step, schema, ctx):
        if step.name in ctx.names:
            raise Fault("K306", f"'{step.name}' adı daha önce verilmiş.")
        ctx.names[step.name] = schema
        return schema

    def run(self, step, table, ctx):
        ctx.names[step.name] = table
        return table

    def explain(self, step):
        return f"Bu tabloya '{step.name}' adı verilir."
