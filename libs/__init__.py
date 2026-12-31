"""Libraries that ship with Koştur (spec 18); installed as the package `kostur_libs`.

One folder per library: <name>/<name>.lib, plus driver.py if it has a `Native` line. The core does not import this package.
"""
from importlib.resources import files


class StandardLibraries:
    _folder = files(__name__)

    def names(self):
        return sorted(f.name for f in self._folder.iterdir() if (f / f"{f.name}.lib").is_file())

    def read(self, name):
        return (self._folder / name / f"{name}.lib").read_bytes() if name in self.names() else None


LIBRARIES = StandardLibraries()
