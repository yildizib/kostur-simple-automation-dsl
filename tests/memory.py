"""An in-memory host: the core runs without any real driver (spec 17.5)."""
import json
import re
from datetime import date

from kostur import approval
from kostur.compiler import Host, compile_task, compute_task
from kostur.drivers import Driver
from kostur.env import MemoryEnvironment
from kostur.permission import permission_of
from kostur.runner import EffectRunner

LIBS = {
    "mem": 'Library mem\n\nFile     .mem\nNative   read with mem, write with mem\n\n'
           'Step     Unchanged\nDo\n  Show\n',  # with a step it is not only a file type, so a task may import it (K610)
    "post": 'Library post\n\nStep     Post\n  to       text\n  body     text\nNative   send with post\n',
    "calc": 'Library calc\n\nStep     Double\n  from     column\n  into     new column\nNative   calculate with double, gives number\n',
    "us": 'Library us\n\nFormat\n  decimal    "."\n  thousands  ","\n  date       "MM/DD/YYYY"\n  yes        "yes"\n  no         "no"\n',
    "tr": 'Library tr\n\nFormat\n  decimal    ","\n  thousands  "."\n  date       "DD.MM.YYYY"\n'
          '  yes        "evet"\n  no         "hayır"\n',
}


class Standard:
    def __init__(self, libs):
        self.libs = libs

    def names(self):
        return sorted(self.libs)

    def read(self, name):
        return self.libs[name].encode() if name in self.libs else None


class World:
    """A folder, drivers and commands, with shortcuts for tests."""

    def __init__(self, tables=None, libs=None, today=date(2026, 12, 31), answers=()):
        files = {name: self.pack(rows) for name, rows in (tables or {}).items()}
        files.update({f"lib/{name}.lib": text.encode() for name, text in (libs or {}).items()})
        self.env = MemoryEnvironment(files, today, answers)
        self.sent, self.reads, self.fail_after = [], [], None
        self.drivers = {
            "mem": Driver("mem", read=self._read, write=self._write),
            "post": Driver("post", params={"to": "text", "body": "text"}, send=self._send,
                           validate=lambda f: None if "@" in f["to"] else "geçersiz adres"),
            "double": Driver("double", params={"from": "column"}, calculate=lambda f: f["from"] * 2),
        }
        self.standard = Standard(dict(LIBS))

    @staticmethod
    def pack(rows):
        """Rows as lists, or 'a|b' lines; every cell of a line is text."""
        rows = [row.split("|") if isinstance(row, str) else row for row in rows]
        return json.dumps(rows, ensure_ascii=False).encode()

    def _read(self, source):
        self.reads.append(source.name)
        return list(enumerate(json.loads(source.read_bytes()), 1))

    def _write(self, target, columns, rows):
        target.write_bytes(self.pack([columns] + [[target.text(v) for v in row] for row in rows]))

    def _send(self, fields, context):
        if self.fail_after is not None and len(self.sent) >= self.fail_after:
            raise OSError("bağlantı yok")
        self.sent.append((fields["to"], fields["body"]))

    @property
    def host(self):
        return Host(self.env, self.drivers, self.standard)

    def check(self, text, with_data=True):
        return compile_task(text.encode(), self.host, with_data)

    def codes(self, text, with_data=True):
        return [d.code for d in self.check(text, with_data).report.sorted()]

    def compute(self, text):
        """(compiled, ctx, tables after each step)."""
        compiled, tables = self.check(text), []
        assert compiled.ok, compiled.report.errors
        ctx = compute_task(compiled, self.host, lambda depth, step, before, after: after and tables.append(after))
        return compiled, ctx, tables

    def table(self, text):
        """The last table as rows of rendered-free values."""
        _, ctx, tables = self.compute(text)
        assert ctx
        return tables[-1].columns, [tuple(row.values.values()) for row in tables[-1].rows]

    def run(self, text):
        """(good, report codes, runner)."""
        compiled, ctx, _ = self.compute(text)
        if ctx is None:
            return False, [d.code for d in compiled.report.sorted()], None
        program = compiled.program
        permission = permission_of(self.env, "t.task", compiled.data, program.task, compiled.libs, program.fmt)
        runner = EffectRunner(program, ctx, self.env, permission)
        return runner.apply(ctx.effects), [d.code for d in compiled.report.sorted()], runner

    def prepare(self, text, name="t.task"):
        return approval.prepare(name, text.encode(), self.host)

    def approve(self, text, name="t.task"):
        """(runner, good); raises what `approve` would report."""
        return approval.approve(name, text.encode(), self.host)

    def rows(self, file):
        return json.loads(self.env.files[file])


def task(steps, imports="mem", use=None, extra="", when=""):
    """A task file; without `use` every .mem file in the steps is allowed."""
    if use is None:
        use = ", ".join(dict.fromkeys(re.findall(r"\w+\.mem", steps)))
    body = "\n".join("  " + line for line in steps.strip("\n").splitlines())
    parts = ["Test", f"Import {imports}" if imports else "", f"When {when}" if when else "", f"Use {use}" if use else "", "Do", body, extra]
    return "\n".join(p for p in parts if p) + "\n"
