"""Finding, loading and combining libraries (spec 16.2, 16.3)."""
from dataclasses import dataclass, field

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
        for reference in imports:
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

    def _load(self, name, line):
        found = self._load_once(name, line)
        self.unresolved |= found is None
        return found

    def _load_once(self, name, line):
        if name in self.loaded:
            return self.loaded[name]
        if name in self.loading:
            chain = " → ".join(self.loading[self.loading.index(name):] + [name])
            self._fail(line, "K603", f"Kütüphaneler birbirini döngüyle import ediyor: {chain}")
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
            self._fail(line, "K607", f"'{name}' hem {path} hem standart kütüphanede var; kendi dosyanıza başka ad verin.")
            return None
        if own is None and shipped is None:
            self._fail(line, "K601", f"'{name}' kütüphanesi bulunamadı. Hazır olanlar: {', '.join(self.standard.names())}. "
                                     f"Kendi kütüphaneniz {path} dosyasında olmalı.")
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
        for reference in library.imports:
            if found := self._load(reference.name, reference.line):
                self._show(scope, reference.name, found)
        for step in library.steps:
            if step.name in CORE_VERBS:
                self._fail(step.line, "K604", f"'{step.name}' çekirdek fiilidir, yeniden tanımlanamaz.")
            elif step.name in self.words:
                self._fail(step.line, "K604", f"'{step.name}' {self.words[step.name]} içinde de tanımlı.")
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
            self._fail(line, "K605", f"'{name}' sürücüsü kurulu değil.")
        elif getattr(driver, job) is None:
            can = [j for j in _JOBS if getattr(driver, j)]
            self._fail(line, "K606", f"'{name}' sürücüsü '{job}' işini yapmıyor; yaptıkları: {', '.join(can)}.")
        else:
            return driver
        return None

    def _check_native(self, step):
        driver = self._driver(step.body.driver, step.body.job, step.body.line)
        params = {p.name: p.type for p in step.params if p.type != "new column"}
        if driver and params != driver.params:
            wanted = ", ".join(f"{n} {t}" for n, t in driver.params.items())
            self._fail(step.line, "K606", f"'{driver.name}' sürücüsünün parametreleri farklı: {wanted}.")

    def _define_file(self, definition, file):
        if definition.extension in self.file_types:
            self._fail(definition.line, "K604", f".{definition.extension} dosya türü iki kez tanımlı.")
            return
        reader = definition.reader and self._driver(definition.reader, "read", definition.line)
        writer = definition.writer and self._driver(definition.writer, "write", definition.line)
        self.file_types[definition.extension] = (definition, reader, writer)

    def suggestion(self, word=None, extension=None):
        """The standard library that would provide a word or an extension."""
        for name in self.standard.names():
            library, _ = parse_library(self.standard.read(name), f"{name}.lib")
            if word in [s.name for s in library.steps] or extension in [f.extension for f in library.files]:
                return name
        return None
