"""The only door to files, clock and terminal (spec 0)."""
import os
import sys
import tempfile
from datetime import date
from pathlib import Path

from .errors import Fault

try:
    import fcntl
except ImportError:  # Windows, WebAssembly: no lock
    fcntl = None

TAKEN = "Bu klasörde başka bir kostur çalışıyor. O bitince yeniden deneyin; hiçbir şey yapılmadı."


class MemoryEnvironment:
    """Files in a dict, a fixed day, scripted answers. For tests and embedding."""

    def __init__(self, files=None, today=date(2026, 12, 31), answers=()):
        self.files, self._today, self.answers = dict(files or {}), today, list(answers)
        self.asked, self.shown = [], []
        self.taken = False  # a test sets this to play another kostur

    def today(self):
        return self._today

    def exists(self, path):
        return path in self.files

    def identity(self, path):
        return path

    def names(self, folder):
        return sorted(path[len(folder) + 1:] for path in self.files if path.startswith(folder + "/"))

    def lock(self):
        if self.taken:
            raise Fault("K512", TAKEN)

    def unlock(self):
        pass

    def read_bytes(self, path):
        return self.files[path]

    def write_bytes(self, path, data):
        self.files[path] = data

    def show(self, text):
        self.shown.append(text)

    def ask(self, question):
        """The answer, or None if nobody can answer."""
        self.asked.append(question)
        return self.answers.pop(0) if self.answers else None


class LocalEnvironment:
    """The folder of the task file, the real clock and the terminal."""

    def __init__(self, folder):
        self.folder = Path(folder)
        self._lock = None
        self._ignores_case = self._probe_case()

    def _probe_case(self):
        text = str(self.folder.resolve())
        return text.swapcase() != text and os.path.exists(text.swapcase())

    def today(self):
        return date.today()

    def exists(self, path):
        return (self.folder / path).is_file()

    def identity(self, path):
        real = os.path.realpath(self.folder / path)
        return real.casefold() if self._ignores_case else real

    def names(self, folder):
        found = self.folder / folder
        return sorted(p.name for p in found.iterdir() if p.is_file()) if found.is_dir() else []

    def lock(self):
        """Held until `unlock` or the end of the process (spec 12.4)."""
        if fcntl is None:
            return
        try:
            (self.folder / ".kostur").mkdir(exist_ok=True)
            self._lock = open(self.folder / ".kostur" / "kilit", "a")
        except OSError:
            return  # a read-only folder: no history or waiting file can be written there either
        try:
            fcntl.flock(self._lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.unlock()
            raise Fault("K512", TAKEN) from None

    def unlock(self):
        if self._lock is not None:
            self._lock.close()
            self._lock = None

    def read_bytes(self, path):
        return (self.folder / path).read_bytes()

    def write_bytes(self, path, data):
        """All or nothing: a temporary file in the same folder, then a rename."""
        target = self.folder / path
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".kostur-")
        try:
            with os.fdopen(handle, "wb") as out:
                out.write(data)
            os.chmod(temporary, target.stat().st_mode & 0o777 if target.exists() else 0o644)
            os.replace(temporary, target)
        except BaseException:
            os.unlink(temporary)
            raise

    def show(self, text):
        print(text)

    def ask(self, question):
        if not sys.stdin.isatty():
            return None
        try:
            return input(question)
        except EOFError:
            return None
