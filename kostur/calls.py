"""Bound library steps, with the same check/run/explain contract as a core verb (spec 11.12, 13)."""
from .ast import Template
from .drivers import Fields
from .effects import Message, SaveEffect, SendEffect, listing
from .errors import Fault
from .evaluate import check_expression, describe, evaluate
from .history import address_of, identity_of, same, sent_notice
from .program import Calculate, Draft, Send
from .schema import EMPTY, MIXED, TYPE_NAMES, UNKNOWN
from .table import Row, Table
from .values import canonical, key_text, kind_of, render
from .verbs.add import add_column


def _check_values(step, schema):
    for name, value in step.values.items():
        wanted = step.types[name]
        if wanted == "pattern":
            continue
        if wanted == "column":
            schema.type(value)
            continue
        found = check_expression(value, schema)
        if found == MIXED:
            schema.unmixed(value.column)
        if found not in (wanted, EMPTY, UNKNOWN):
            hint = f' Write it inside a text: "{{{describe(value)}}}"' if wanted == "text" else ""
            raise Fault("K303", f"The field '{name}' needs {TYPE_NAMES[wanted]}, but '{describe(value)}' is {TYPE_NAMES[found]}.{hint}")


def _fields(step, row, ctx, written={}):
    values = {}
    for name, value in step.values.items():
        kind = step.types[name]
        if name in written:
            values[name] = written[name]
        elif kind == "pattern":
            values[name] = value
        else:
            values[name] = row.values[value] if kind == "column" else evaluate(value, row, ctx)
    return Fields(values, lambda v: canonical(v, ctx.fmt))


class CalculateStep:
    node = Calculate

    def check(self, step, schema, ctx):
        _check_values(step, schema)
        schema.must_be_new(step.target)
        return schema.adding(step.target, step.result)

    def run(self, step, table, ctx):
        # Text written in the task goes to the driver as written: `with ""` deletes, it is not an empty cell.
        written = {name: "".join(value.parts) for name, value in step.values.items()
                   if isinstance(value, Template) and all(isinstance(part, str) for part in value.parts)}

        def value(row):
            fields = _fields(step, row, ctx, written)
            if None in fields.values():
                return None
            try:
                result = step.driver.calculate(fields)
            except Fault as fault:
                raise Fault("K507", f"{step.word}: {fault.message} ({row.place()})") from None
            except Exception as error:
                raise Fault("K507", f"{step.word} could not be calculated: {error} ({row.place()})") from error
            if isinstance(result, str):
                result = result.strip() or None
            try:
                right = result is None or kind_of(result).value == step.result
            except TypeError:
                right = False
            if not right:
                raise Fault("K507", f"{step.word} produced something other than {TYPE_NAMES[step.result]} ({row.place()}).")
            return result
        return add_column(table, step.target, value)

    def explain(self, step, today):
        given = ", ".join(f"{n}: {v if isinstance(v, str) else describe(v)}" for n, v in step.values.items())
        return f"The column '{step.target}' is calculated with {step.word} ({given})."


class SendStep:
    node = Send

    def check(self, step, schema, ctx):
        _check_values(step, schema)
        if step.once_per:
            schema.type(step.once_per)
        for problem in ctx.problems:
            schema.type(problem.column)
        return schema

    def _ready(self, step, table, ctx):
        """[(row, fields)] of the rows that could be sent (spec 13.2, steps 1-3)."""
        rows = self._without_empty(table.rows, [p.column for p in ctx.problems], ctx)
        ready = []
        for row in rows:
            fields = _fields(step, row, ctx)
            if empty := [n for n, v in fields.items() if v is None]:
                raise Fault("K504", self._empty_message(step, empty[0], row))
            if step.driver.validate and (problem := step.driver.validate(fields)):
                ctx.add("B04", f"Skipped, {problem} ({row.place()})")
                continue
            ready.append((row, fields))
        return ready

    def run(self, step, table, ctx):
        ctx.history.load()
        ready = self._ready(step, table, ctx)
        messages = self._once_per(step, ready, ctx) if step.once_per else [(r, f, None) for r, f in ready]
        ctx.effects.append(SendEffect(step.word, step.driver, tuple(Message(f, k, r.place()) for r, f, k in messages),
                                      identity_of(ctx.title, step), ctx.place(step.line), step.every_days))
        return table.with_rows(row for row, _, _ in messages)

    @staticmethod
    def _without_empty(rows, columns, ctx):
        for column in columns:
            skipped = [r for r in rows if r.values[column] is None]
            for row in skipped:
                ctx.add("B01", f"'{column}' is empty, skipped ({row.place()})")
            rows = [r for r in rows if r.values[column] is not None]
        return rows

    @staticmethod
    def _empty_message(step, name, row):
        def columns(expr):
            if hasattr(expr, "column"):
                return [expr.column]
            return [c for part in (getattr(expr, "parts", None) or [getattr(expr, "left", None), getattr(expr, "right", None)])
                    for c in columns(part)] if hasattr(expr, "parts") or hasattr(expr, "left") else []
        cause = next((c for c in columns(step.values[name]) if row.values[c] is None), None)
        if cause is None:
            return f"The field '{name}' stayed empty ({row.place()})."
        return (f"The field '{name}' is empty because '{cause}' is empty ({row.place()}). "
                f"To skip it: Problem {cause} is empty: skip and tell me")

    def _once_per(self, step, ready, ctx):
        found, result, sent_before = {}, [], []
        for row, fields in ready:
            value = row.values[step.once_per]
            if value is None:
                ctx.add("B01", f"'{step.once_per}' is empty, skipped ({row.place()})")
                continue
            key = same(value)
            if key in found:
                raise Fault("K505", self._twice(step.once_per, found[key], row))
            found[key] = row
        for row, fields in ready:
            if row.values[step.once_per] is None:
                continue
            key = key_text(row.values[step.once_per])
            if ctx.history.already_sent(identity_of(ctx.title, step), key, ctx.planned, step.every_days):
                sent_before.append(key)
            else:
                result.append((row, fields, key))
        if sent_before:
            ctx.add("B05", sent_notice(sent_before))
        return result

    @staticmethod
    def _twice(column, first, second):
        one, other = (key_text(row.values[column]) for row in (first, second))
        places = f"({first.place()}; {second.place()})"
        if one != other:
            return (f"'{one}' and '{other}' of '{column}' count as the same {places}. Write them in the same way in the file; "
                    f"then they can be joined into one row: Total <column> by {column}, ... as <new-column>")
        return (f"The value {one} of '{column}' is in two rows {places}. "
                f"Join them into one row first: Total <column> by {column}, ... as <new-column>")

    def explain(self, step, today):
        limit = " Every run sends it again."
        if step.once_per:
            often = f"at most once in {step.every_days} days" if step.every_days else "only once"
            limit = f" For the same '{step.once_per}', {often}."
        return f"One {step.word.removeprefix('Send ')} is sent for every row ({self._fields_of(step)}).{limit}"

    @staticmethod
    def _fields_of(step):
        return "; ".join(f"{n}: {describe(v)}" for n, v in step.values.items())


LAST_SENT = "last sent"  # a field name has no space, so no field of a channel can have this name


class DraftStep(SendStep):
    """The records of a send step, shown or written and never sent (spec 13.4)."""
    node = Draft

    def run(self, step, table, ctx):
        ready = self._ready(step, table, ctx)
        sent = [ctx.history.last_sent_to(ctx.title, step.sending, address_of(fields)) for _, fields in ready]
        if step.file:
            rows = tuple(Row({**fields, LAST_SENT: day}, row.origin) for (row, fields), day in zip(ready, sent))
            drafts = Table((*step.types, LAST_SENT), rows)
            ctx.effects.append(SaveEffect(step.file, drafts, ctx.place(step.line), ctx.old_file(step.file), what="drafts"))
        else:
            title = f"{step.word}: {len(ready)} drafts, nothing is sent"
            remarks = [day and f"this task really sent to this address on {render(day, ctx.fmt)}" for day in sent]
            ctx.tell("\n".join([title, *listing((fields for _, fields in ready), remarks)]).rstrip() + "\n")
        return table.with_rows(row for row, _ in ready)

    def explain(self, step, today):
        place = f"written to the file {step.file}" if step.file else "shown on the screen"
        return f"One draft {step.word.removeprefix('Draft ')} is {place} for every row ({self._fields_of(step)}). Nothing is sent."
