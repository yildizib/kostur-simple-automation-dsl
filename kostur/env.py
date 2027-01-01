"""The only door to files, clock and terminal (spec 0)."""
import os
import shutil
import sys
import tempfile
from datetime import date
from pathlib import Path, PurePosixPath
from unicodedata import normalize

from .errors import Fault

try:
    import fcntl
except ImportError:  # Windows, WebAssembly: no lock
    fcntl = None

TAKEN = "Another kostur is running in this folder. Try again when it is done; nothing was done."


class MemoryEnvironment:
    """Files in a dict, a fixed day, scripted answers. For tests and embedding."""

    def __init__(self, files=None, today=date(2026, 12, 31), answers=()):
        self.files, self._today, self.answers = dict(files or {}), today, list(answers)
        self.days = {}  # path -> the day it was written, if not today
        self.asked, self.shown = [], []
        self.taken = False  # a test sets this to play another kostur

    def today(self):
        return self._today

    def exists(self, path):
        return path in self.files

    def identity(self, path):
        return path

    def files_in(self, folder):
        """The names of the files in a folder, not those in folders below it. None if there is no such folder."""
        start = f"{folder}/" if folder else ""  # "" is the folder of the task
        inside = [path[len(start):] for path in self.files if path.startswith(start)]
        return sorted(name for name in inside if "/" not in name) if inside else None

    def lock(self):
        if self.taken:
            raise Fault("K512", TAKEN)

    def unlock(self):
        pass

    def read_bytes(self, path):
        return self.files[path]

    def write_bytes(self, path, data):
        self.files[path] = data
        self.days.pop(path, None)

    def written_on(self, path):
        return self.days.get(path, self._today)

    def add_copy(self, path, copy):
        """Gives the file a second name. False, and nothing is done, if that name is taken."""
        if copy in self.files:
            return False
        self.files[copy], self.days[copy] = self.files[path], self.written_on(path)
        return True

    def remove(self, path):
        del self.files[path]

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

    def _at(self, path):
        """Where a file is. Its name on the disk may have the other Unicode form, with a letter such as `s` and its sign apart."""
        place = self.folder / path
        if str(path).isascii() or os.path.lexists(place):
            return place
        place = self.folder
        for part in PurePosixPath(path).parts:
            if not os.path.lexists(place / part) and place.is_dir():
                part = next((name for name in os.listdir(place) if normalize("NFC", name) == normalize("NFC", part)), part)
            place /= part
        return place

    def today(self):
        return date.today()

    def exists(self, path):
        return self._at(path).is_file()

    def identity(self, path):
        real = normalize("NFC", os.path.realpath(self._at(path)))
        return real.casefold() if self._ignores_case else real

    def files_in(self, folder):
        """The names of the files in a folder, not those in folders below it. None if there is no such folder."""
        found = self._at(folder)
        return sorted(normalize("NFC", p.name) for p in found.iterdir() if p.is_file()) if found.is_dir() else None

    def lock(self):
        """Held until `unlock` or the end of the process (spec 12.4)."""
        if fcntl is None:
            return
        try:
            (self.folder / ".kostur").mkdir(exist_ok=True)
            self._lock = open(self.folder / ".kostur" / "lock", "a")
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
        return self._at(path).read_bytes()

    def write_bytes(self, path, data):
        """All or nothing: a temporary file in the same folder, then a rename."""
        target = self._at(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".kostur-")
        try:
            with os.fdopen(handle, "wb") as out:
                out.write(data)
            os.chmod(temporary, target.stat().st_mode & 0o777 if target.exists() else 0o644)
            os.replace(temporary, target)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise

    def written_on(self, path):
        return date.fromtimestamp(self._at(path).stat().st_mtime)

    def add_copy(self, path, copy):
        """Gives the file a second name in one step. False, and nothing is done, if that name is taken."""
        source, target = os.path.realpath(self._at(path)), self._at(copy)
        target.parent.mkdir(parents=True, exist_ok=True)
        if os.path.lexists(target):
            return False
        try:
            os.link(source, target)
        except FileExistsError:
            return False
        except OSError:  # a disk without second names, such as a USB stick: a whole copy, then its name
            handle, temporary = tempfile.mkstemp(dir=target.parent, prefix=".kostur-")
            os.close(handle)
            try:
                shutil.copy2(source, temporary)
                os.rename(temporary, target)
            except BaseException:
                Path(temporary).unlink(missing_ok=True)
                raise
        return True

    def remove(self, path):
        self._at(path).unlink()

    def show(self, text):
        print(text)

    def ask(self, question):
        if not sys.stdin.isatty():
            return None
        try:
            return input(question)
        except EOFError:
            return None
