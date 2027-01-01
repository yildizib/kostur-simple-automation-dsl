"""Generated courses of several days, and a separate calculation of who gets which e-mail on which day (E11-C1).

Written from `spec.md` 12.2, 12.4, 12.6, 13.2 and 13.3 alone; nothing of `kostur` is imported here.
"""
import random
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, timedelta

PEOPLE = ("Can", "Ece", "Oya", "Umut", "Kaya", "Naz", "Efe", "Doruk")
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
NO_TERMINAL = ()


@dataclass(frozen=True)
class Step:
    """A send step. `key` is the column of `once per`, or None with `every time`; `days` belongs to `every n days`."""
    key: str | None
    days: int | None

    def how(self):
        if self.key is None:
            return "every time"
        return f"once per {self.key}" + (f" every {self.days} days" if self.days else "")


@dataclass(frozen=True)
class Version:
    """One state of the task file. `limit` is that of `Send without asking`, or None with `Ask me`."""
    greeting: str
    limit: int | None


@dataclass(frozen=True)
class Event:
    action: str  # run, prepare or approve
    day: date
    version: Version
    rows: tuple  # (name, address, number of the event)
    answers: tuple


@dataclass(frozen=True)
class Course:
    when: str  # "", "day", "weekday", a day name, or the day of the month as a number
    steps: tuple
    events: tuple

    def text(self, version):
        asked = {"": "", "day": "When every day at 08:00\n", "weekday": "When every weekday at 08:00\n"}.get(self.when)
        if asked is None:
            asked = f"When every month on day {self.when} at 08:00\n" if self.when.isdigit() else f"When every {self.when} at 08:00\n"
        sends = "".join(f'  Post {step.how()}\n    to adres\n    body "{version.greeting} {{ad}} {{no}} {number}"\n'
                        for number, step in enumerate(self.steps))
        last = "Ask me before Post" if version.limit is None else f"Send without asking Post, at most {version.limit}"
        return f"Test\nImport mem, post\n{asked}Use a.mem, Post\nDo\n  Open a.mem\n{sends}{last}\n"


def generate(seed):
    rnd = random.Random(f"course-{seed}")
    when = rnd.choice(["", "day", "weekday", rnd.choice(WEEKDAYS), str(rnd.randint(1, 28))])
    kinds = [Step(None, None), Step("ad", None), Step("ad", rnd.randint(1, 6)), Step("adres", rnd.randint(1, 6))]
    steps = [rnd.choice(kinds)]
    if rnd.random() < 0.3:
        steps.append(rnd.choice([step for step in kinds if step.key != steps[0].key]))
    versions = [Version("Hello", rnd.choice([None, 2, 4, 6, 9, 12]))]
    versions += [Version("Dear", versions[0].limit), Version("Hello", rnd.choice([1, 5, 8]) if versions[0].limit is None else None)]
    homes = {name: f"{name.lower()}@x" for name in PEOPLE}
    day, version, events = date(2027, 1, 1) + timedelta(days=rnd.randrange(60)), versions[0], []
    for number in range(1, rnd.randint(6, 12) + 1):
        day += timedelta(days=rnd.choice([0, 1, 1, 1, 2, 3, 7]))
        if rnd.random() < 0.12:
            version = rnd.choice(versions)
        if rnd.random() < 0.2:
            homes[rnd.choice(PEOPLE)] = f"new{number}@x"
        rows = []
        for name in sorted(rnd.sample(PEOPLE, rnd.choice([0, 1, 2, 3, 3, 4, 5]))):
            address = "nowhere" if rnd.random() < 0.05 else homes[name]
            rows.append((name.upper() if rnd.random() < 0.2 else name, address.upper() if rnd.random() < 0.2 else address, number))
        answers = NO_TERMINAL if rnd.random() < 0.08 else tuple(rnd.choices(["y", "n", "list"], [70, 22, 8], k=40))
        events.append(Event(rnd.choice(["run", "prepare", "prepare", "approve", "approve"]), day, version, tuple(rows), answers))
    return Course(when, tuple(steps), tuple(events))


# --- the separate calculation --------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Record:
    name: str
    address: str
    text: str  # without the number of the step, which stands at its end

    def key(self, step):
        return (self.name if step.key == "ad" else self.address).lower()


@dataclass
class Prepared:
    day: date
    planned: date
    version: Version
    waits: dict  # number of the step -> records


@dataclass
class Outcome:
    """What one event does."""
    sent: list = field(default_factory=list)  # (address, text)
    questions: int = 0
    refused: str = ""  # the code, if the command does nothing


class Calculation:
    """Plays a course. `seen` counts what happened, so that a test can ask for every situation."""

    def __init__(self, course):
        self.course, self.seen = course, Counter()
        self.last_sent = [{} for _ in course.steps]  # key -> (planned day, as it was written)
        self.waiting = []
        self.approved, self.approved_for = {}, None  # (step, address in small letters) -> as it was written

    def play(self, event):
        self.event, self.out, self.answers = event, Outcome(), list(event.answers)
        self.seen[event.action] += 1
        getattr(self, f"_{event.action}")()
        return self.out

    def planned(self, day):
        when = self.course.when
        while not (when in ("", "day") or (when == "weekday" and day.weekday() < 5)
                   or (when in WEEKDAYS and day.weekday() == WEEKDAYS.index(when)) or (when.isdigit() and day.day == int(when))):
            day -= timedelta(days=1)
        return day

    # the rules of 13.2 and 13.3

    def _due(self, number, record, planned):
        step = self.course.steps[number]
        if step.key is None:
            return True
        before = self.last_sent[number].get(record.key(step))
        if before is None:
            return True
        if step.days and (planned - before[0]).days >= step.days:
            self.seen["sent again after its days"] += 1
            return True
        self.seen["skipped, sent before"] += 1
        if before[1] not in (record.name, record.address):
            self.seen["skipped, in other letters"] += 1
        return False

    def _computed(self, planned):
        """Every step sees all rows with a usable address, also those that the step before has sent already (13.2)."""
        greeting = self.event.version.greeting
        usable = [Record(name, address, f"{greeting} {name} {no}") for name, address, no in self.event.rows if "@" in address]
        result = {}
        for number in range(len(self.course.steps)):
            due = [record for record in usable if self._due(number, record, planned)]
            if due:
                result[number] = due
        return result

    def _send(self, number, records, planned):
        step = self.course.steps[number]
        for record in records:
            self.out.sent.append((record.address, f"{record.text} {number}"))
            if step.key:
                before = self.last_sent[number].get(record.key(step), (planned, ""))
                self.last_sent[number][record.key(step)] = (max(planned, before[0]), record.name if step.key == "ad" else record.address)
        self.seen[step.how().split(" every ")[0].replace("adres", "ad") + (" every n days" if step.days else "")] += len(records)

    # the questions of 12.2

    def _ask(self, with_list=True):
        while True:
            self.out.questions += 1
            answer = self.answers.pop(0) if self.answers else None
            if answer != "list" or not with_list:
                return answer
            self.seen["list"] += 1

    # the rules of 12.6

    def _free(self, effects):
        """({step: records without a question}, {step: the others})"""
        version = self.event.version
        if version.limit is None:
            return {}, effects
        over = sum(map(len, effects.values())) > version.limit
        if effects and over:
            self.seen["above the limit"] += 1
        known = self.approved if self.approved_for == version else {}
        if effects and self.approved and not known:
            self.seen["approval of another version"] += 1
        free, others = {}, {}
        for number, records in effects.items():
            for record in records:
                written = known.get((number, record.address.lower()))
                if written is None or over:
                    others.setdefault(number, []).append(record)
                    if known and not over:
                        self.seen["a new address"] += 1
                else:
                    free.setdefault(number, []).append(record)
                    self.seen["without a question"] += 1
                    self.seen["without a question, in other letters"] += written != record.address
        return free, others

    def _approve_addresses(self, number, records):
        if self.event.version.limit is None:
            return
        if self.approved_for != self.event.version:
            self.approved, self.approved_for = {}, self.event.version
        for record in records:
            self.approved.setdefault((number, record.address.lower()), record.address)

    # the commands

    def _run(self):
        planned = self.planned(self.event.day)
        effects = self._computed(planned)
        free, others = self._free(effects)
        for number in effects:
            self._send(number, free.get(number, []), planned)
            if number not in others:
                continue
            if self._ask() == "y":
                self._approve_addresses(number, others[number])
                self._send(number, others[number], planned)
            else:
                self.seen["refused in a run"] += 1

    def _prepare(self):
        planned = self.planned(self.event.day)
        self.seen["a late preparation"] += planned != self.event.day
        effects = self._computed(planned)
        for old in self.waiting:
            for number, records in list(old.waits.items()):
                step = self.course.steps[number]
                new = {record.key(step) for record in effects.get(number, [])} if step.key else set()
                old.waits[number] = [record for record in records if not step.key or record.key(step) not in new]
                self.seen["replaced by a newer record"] += len(records) - len(old.waits[number])
        free, others = self._free(effects)
        for number, records in free.items():
            self._send(number, records, planned)
        self._keep([*self.waiting, Prepared(self.event.day, planned, self.event.version, others)])

    def _approve(self):
        if not self.waiting:
            self.out.refused = "nothing"
            return
        if self.waiting[-1].version != self.event.version:
            self.out.refused = "K510"
            self.seen["the task changed after the preparation"] += 1
            return
        if self.event.answers == NO_TERMINAL:
            self._without_a_person()
            return
        for prepared in reversed(self.waiting):
            if not prepared.waits:
                continue
            self.seen["an older preparation"] += prepared is not self.waiting[-1]
            if prepared.version != self.event.version:
                self.seen["an older form"] += 1
                if self._ask() == "y":
                    prepared.waits = {}
                continue
            for number, records in list(prepared.waits.items()):
                self._decide(prepared, number, [record for record in records if self._due(number, record, prepared.planned)])
        self._keep(self.waiting)

    def _decide(self, prepared, number, records):
        prepared.waits[number] = records
        if not records:
            return
        if self._ask() == "y":
            self.seen["a late approval"] += prepared.day != self.event.day
            self._approve_addresses(number, records)
            self._send(number, records, prepared.planned)
            prepared.waits[number] = []
        elif self._ask(with_list=False) == "y":
            self.seen["deleted"] += 1
            prepared.waits[number] = []
        else:
            self.seen["refused, still waiting"] += 1

    def _without_a_person(self):
        """Every question stays open: of each effect the one to send and the one to delete, of an older form only the second."""
        self.seen["no terminal"] += 1
        for prepared in self.waiting:
            if prepared.version != self.event.version:
                self.out.questions += bool(prepared.waits)
                continue
            due = {number: [record for record in records if self._due(number, record, prepared.planned)]
                   for number, records in prepared.waits.items()}
            if any(due.values()):
                self.out.questions += 2 * sum(map(bool, due.values()))
            else:
                prepared.waits = {}
        self._keep(self.waiting)

    def _keep(self, prepared):
        """Of the older preparations only those with something waiting; the last one always."""
        for one in prepared:
            one.waits = {number: records for number, records in one.waits.items() if records}
        self.waiting = [one for one in prepared[:-1] if one.waits] + [prepared[-1]]

    def still_waits(self):
        """[(day, [addresses of each step])], the oldest first."""
        return [(one.day, [[record.address for record in records] for records in one.waits.values()]) for one in self.waiting]
