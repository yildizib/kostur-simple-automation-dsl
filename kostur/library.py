"""Finding, loading and combining libraries (spec 16.2, 16.3)."""
from dataclasses import dataclass, field
from functools import cached_property

from . import ast
from .library_parser import parse_library
from .verbs import CORE_VERBS

_JOBS = ("read", "write", "send", "calculate")


@dataclass
class Scope:
    """What one file can see: its own steps and those of its direct imports."""
    file: str = ""
    steps: dict = field(default_factory=dict)  # word -> (StepDef, Scope)
    files: dict = field(default_factory=dict)  # extension -> library name
    owners: dict = field(default_factory=dict)  # word -> library name


class Libraries:
    """`standard` has names() and read(name) -> bytes or None; `drivers` maps names to Driver."""

    def __init__(self, folder, standard, drivers, report):
        self.folder, self.standard, self.drivers, self.report = folder, standard, drivers, report
        self.loaded, self.loading = {}, []
        self.words, self.file_types = {}, {}
        self.files = set()  # lib/ files that were read
        self.broken = False  # an error was reported
        self.unresolved = False  # an import is missing, so unknown words may come from it

    def task_scope(self, imports):
        """(Scope, {library name: Format})."""
        scope, formats = Scope(), {}
        for reference in self._importable(imports):
            found = self._load(reference.name, reference.line)
            if found:
                self._show(scope, reference.name, found)
                if found[0].format:
                    formats[reference.name] = found[0].format
        return scope, formats

    @staticmethod
    def _show(scope, name, found):
        library, own = found
        for step in library.steps:
            scope.steps[step.name] = (step, own)
            scope.owners[step.name] = name
        for definition in library.files:
            scope.files[definition.extension] = name

    @cached_property
    def _shipped(self):
        """{name: parsed library} of the standard libraries."""
        return {name: parse_library(self.standard.read(name), f"{name}.lib")[0] for name in self.standard.names()}

    def needs_no_import(self, name):
        """Whether a standard library defines nothing but file types and channels; those are known without an import."""
        library = self._shipped.get(name)
        return bool(library and (library.files or library.steps) and not library.format and all(s.channel for s in library.steps))

    def _importable(self, imports):
        """Reports the imports of file types and channels (K610) and returns the others."""
        needless = list(dict.fromkeys(r.name for r in imports if self.needs_no_import(r.name) or self._is_channel(r.name)))
        if not needless:
            return imports
        others = [r for r in imports if r.name not in needless]
        channels = [name for name in needless if name not in self._shipped]
        shipped = [self._shipped[name] for name in needless if name in self._shipped]
        types = ", ".join(f".{f.extension}" for library in shipped for f in library.files)
        fix = f"Write: Import {', '.join(r.name for r in others)}" if others else "Delete the Import line."
        known = [f"{types} files"] if types else []
        words = [step for library in shipped for step in library.steps]
        known += [f"'{step.name}'" for step in words] + [f"'Draft {channel}'" for channel in channels]
        for step in words:
            old = step.channel.capitalize()
            fix = f"{fix.rstrip('.')}; where '{old}' stood, in Use, in Do and after 'Ask me before', write: {step.name}"
        for channel in channels:
            old, draft = channel.capitalize(), f"Draft {channel}"
            fix = (f"{fix.rstrip('.')}; where '{old}' stood in Do, write: {draft}, or {draft} as <file>. It sends nothing, "
                   f"so delete '{old}' from Use and Ask me. To really send, write Send {channel} in all three places")
        verb = "are" if types or len(known) > 1 else "is"
        self._fail(imports[0].line, "K610", f"{' and '.join(known)} {verb} known without an import. {fix}")
        return others

    def find_file_type(self, extension, scope, line):
        """The library of an extension that `scope` sees: an imported one, else a standard one. None if there is none."""
        if extension not in scope.files:
            name = next((n for n, library in self._shipped.items()
                         if self.needs_no_import(n) and extension in [f.extension for f in library.files]), None)
            if name is None:
                return None
            if name not in self.loaded:
                self._read(name, self.standard.read(name), line)
            scope.files[extension] = name
        return scope.files[extension]

    def find_step(self, word, scope, line):
        """(StepDef, Scope) of a word that `scope` sees: an imported or own one, else a standard channel. None if there is none."""
        if word not in scope.steps:
            name = next((n for n, library in self._shipped.items()
                         if self.needs_no_import(n) and word in [s.name for s in library.steps]), None)
            if name is None:
                return None
            if name not in self.loaded:
                self._read(name, self.standard.read(name), line)
            found = self.loaded[name][1].steps.get(word)
            if found is None:  # the same channel is in another library too, which is reported (K604)
                self.unresolved = True
                return None
            scope.steps[word] = found
            scope.owners[word] = name
        return scope.steps[word]

    def channels(self, scope=None):
        """The channels that `scope` can use; without one, those known without an import."""
        shipped = {s.channel for name, library in self._shipped.items() if self.needs_no_import(name) for s in library.steps}
        return sorted(shipped | {step.channel for step, _ in (scope.steps.values() if scope else ()) if step.channel})

    def _is_channel(self, name):
        """Whether an import names a channel instead of a library."""
        return name in self.channels() and name not in self._shipped and not self.folder.exists(f"lib/{name}.lib")

    def known_file_types(self, scope):
        """The extensions that `scope` can use, for a message."""
        shipped = {f.extension for name, library in self._shipped.items() if self.needs_no_import(name) for f in library.files}
        return ", ".join(f".{extension}" for extension in sorted(shipped | set(scope.files)))

    def _load(self, name, line):
        found = self._load_once(name, line)
        self.unresolved |= found is None
        return found

    def _load_once(self, name, line):
        if name in self.loaded:
            return self.loaded[name]
        if name in self.loading:
            chain = " → ".join(self.loading[self.loading.index(name):] + [name])
            self._fail(line, "K603", f"Libraries import each other in a loop: {chain}")
            return None
        data = self._find(name, line)
        if data is None:
            self.loaded[name] = None
            return None
        self.loading.append(name)
        try:
            return self._read(name, data, line)
        finally:
            self.loading.pop()

    def _fail(self, line, code, message):
        self.broken = True
        self.report.add(line, code, message)

    def _find(self, name, line):
        path = f"lib/{name}.lib"
        own = self.folder.read_bytes(path) if self.folder.exists(path) else None
        shipped = self.standard.read(name)
        if own is not None and shipped is not None:
            self._fail(line, "K607", f"'{name}' is in both {path} and the standard libraries; give your own file another name.")
            return None
        if own is None and shipped is None:
            self._fail(line, "K601", f"The library '{name}' was not found. The ready ones: {', '.join(self.standard.names())}. "
                                     f"Your own library must be in the file {path}.")
        if own is not None:
            self.files.add(path)
        return own if own is not None else shipped

    def _read(self, name, data, line):
        file = f"{name}.lib"
        library, found = parse_library(data, file)
        with self.report.enter(file, line):
            for diagnostic in found:
                self.broken |= diagnostic.is_error
                self.report.add(diagnostic.line, diagnostic.code, diagnostic.message)
            self.loaded[name] = result = self.define(library, file)
        return result

    def define(self, library, file):
        """Registers the definitions of a parsed library; its body steps are bound later."""
        scope = Scope(file)
        for reference in self._importable(library.imports):
            if found := self._load(reference.name, reference.line):
                self._show(scope, reference.name, found)
        for step in library.steps:
            if step.name in CORE_VERBS or step.name in ("Send", "Draft"):
                self._fail(step.line, "K604", f"'{step.name}' is a verb of the core and cannot be defined again.")
            elif step.name in self.words:
                self._fail(step.line, "K604", f"'{step.name}' is also defined in {self.words[step.name]}.")
            else:
                self.words[step.name] = file
                scope.steps[step.name] = (step, scope)
            if isinstance(step.body, ast.Native):
                self._check_native(step)
        for definition in library.files:
            self._define_file(definition, file)
            scope.files[definition.extension] = library.name
        return library, scope

    def _driver(self, name, job, line):
        driver = self.drivers.get(name)
        if driver is None:
            self._fail(line, "K605", f"The driver '{name}' is not installed.")
        elif getattr(driver, job) is None:
            can = [j for j in _JOBS if getattr(driver, j)]
            self._fail(line, "K606", f"The driver '{name}' does not do '{job}'; it does: {', '.join(can)}.")
        else:
            return driver
        return None

    def _check_native(self, step):
        driver = self._driver(step.body.driver, step.body.job, step.body.line)
        params = {p.name: p.type for p in step.params if p.type != "new column"}
        if driver and params != driver.params:
            wanted = ", ".join(f"{n} {t}" for n, t in driver.params.items())
            self._fail(step.line, "K606", f"The parameters of the driver '{driver.name}' are different: {wanted}.")

    def _define_file(self, definition, file):
        if definition.extension in self.file_types:
            self._fail(definition.line, "K604", f"The file type .{definition.extension} is defined twice.")
            return
        reader = definition.reader and self._driver(definition.reader, "read", definition.line)
        writer = definition.writer and self._driver(definition.writer, "write", definition.line)
        self.file_types[definition.extension] = (definition, reader, writer)

    def suggestion(self, word):
        """The standard library that would provide a word."""
        return next((name for name, library in self._shipped.items() if word in [s.name for s in library.steps]), None)
