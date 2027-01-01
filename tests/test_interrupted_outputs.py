"""E10-C2: wherever the writing of an output is stopped, the old result is complete, under its own name or in `old`."""
import errno
import os
import sys
from itertools import count
from types import SimpleNamespace

import pytest

from kostur import env, outputs
from kostur.env import LocalEnvironment
from kostur.errors import Fault

FILE, OLD, NEW = "çıktı/özet.csv", b"old;result\n" * 50, b"new;result\n" * 50
OURS = (env.__file__, outputs.__file__)


class Stop:
    """Calls `act` before every step of the writing: each instruction of `kostur`, and each line of the modules it calls."""

    def __init__(self, act):
        self.act = act

    def __enter__(self):
        self.before = sys.gettrace()
        sys.settrace(self.trace)

    def __exit__(self, *_):
        sys.settrace(self.before)

    def trace(self, frame, event, _):
        ours = frame.f_code.co_filename in OURS
        frame.f_trace_opcodes = ours
        if event == ("opcode" if ours else "line"):
            sys.settrace(None)
            self.act(ours)
            sys.settrace(self.trace)
        return self.trace


@pytest.fixture(params=["links", "no links"])
def disk(request, monkeypatch):
    if request.param == "no links":  # such as a USB stick
        def refuse(*_, **__):
            raise OSError(errno.EPERM, "no links here")
        monkeypatch.setattr(os, "link", refuse)


def folder_with_a_result(tmp_path, name, copies=0):
    folder = tmp_path / name
    (folder / "çıktı").mkdir(parents=True)
    (folder / FILE).write_bytes(OLD)
    os.utime(folder / FILE, (1_800_000_000,) * 2)
    made = LocalEnvironment(folder)
    for _ in range(copies):  # the names `<day>` and `<day> (2)` are taken by other results
        copy = next(c for c in outputs.copies_of(made, FILE) if not made.exists(c))
        made.write_bytes(copy, b"another result")
    return folder, made


def store(made, old=outputs.KEEP):
    return outputs.store(made, SimpleNamespace(file=FILE, old=old), NEW)


def results(folder):
    """What a person finds: the complete files, without the temporary ones."""
    return {p.relative_to(folder / "çıktı").as_posix(): p.read_bytes() for p in (folder / "çıktı").rglob("*")
            if p.is_file() and not p.name.startswith(".kostur-")}


def old_is_there(folder):
    found = results(folder)
    return found["özet.csv"] in (OLD, NEW) and any(data == OLD for data in found.values())


@pytest.mark.parametrize("copies", [0, 2])
def test_e10_t08_c2_at_every_step_of_the_writing_the_old_result_is_complete(tmp_path, disk, copies):
    """What is on the disk at a step is what stays when the program is killed or the power goes there."""
    folder, made = folder_with_a_result(tmp_path, "a", copies)
    seen = []
    with Stop(lambda ours: seen.append(old_is_there(folder))):
        store(made)
    assert len(seen) > 200 and all(seen)
    assert results(folder)["özet.csv"] == NEW and old_is_there(folder)


@pytest.mark.parametrize("error", [KeyboardInterrupt, OSError])
def test_e10_t08_c2_an_interruption_at_any_step_leaves_the_old_result(tmp_path, disk, error):
    stop_at_every_step(tmp_path, error)


def stop_at_every_step(tmp_path, error):
    """Writes an output again and again, each time stopped one step later, until nothing is left to stop."""
    for stop in count():
        folder, made = folder_with_a_result(tmp_path, str(stop))
        steps = count()

        def act(ours, steps=steps, stop=stop):
            if ours and next(steps) == stop:
                raise error("stopped here")
        try:
            with Stop(act):
                store(made)
        except (error, Fault):
            pass
        assert old_is_there(folder), f"stopped at step {stop}: {sorted(results(folder))}"
        if next(steps) <= stop:
            break  # the writing was done before this step
    assert stop > 200


def test_e10_t08_c2_a_file_that_is_replaced_is_the_old_or_the_new_one_at_every_step(tmp_path):
    folder, made = folder_with_a_result(tmp_path, "a")
    seen = []
    with Stop(lambda ours: seen.append(results(folder))):
        store(made, outputs.REPLACE)
    assert all(found in ({"özet.csv": OLD}, {"özet.csv": NEW}) for found in seen) and seen[0] != results(folder)
