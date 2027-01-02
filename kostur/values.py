"""Values, literals, cell texts and rendering (spec 3.4, 6, 7.3).

Number is Decimal, Date is date, Bool is bool, Text is str, Empty is None.
"""
import re
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal
from enum import Enum

from .errors import SyntaxFault

NUMBERS = Context(prec=28, rounding=ROUND_HALF_EVEN)
MAX_DAYS = 100_000


class Kind(Enum):
    NUMBER = "number"
    DATE = "date"
    BOOL = "yes/no"
    TEXT = "text"
    EMPTY = "empty"


@dataclass(frozen=True)
class RelativeDay:
    """`today` or `<n> days ago`; resolved when the run fixes its date."""
    days: int

    def resolve(self, today):
        return today - timedelta(days=self.days)


@dataclass(frozen=True)
class MonthEnd:
    """`last day of last month` or `last day of this month`."""
    which: str  # "last" | "this"

    def resolve(self, today):
        return Period(self.which, "month").resolve(today)[1]


@dataclass(frozen=True)
class Period:
    """A run of whole days around today, such as `last month` or `next 7 days` (spec 3.5)."""
    which: str  # "last" | "this" | "next"
    unit: str  # "week" | "month" | "year" | "days"
    count: int = 1

    def resolve(self, today):
        """Its first and last day; both belong to it."""
        if self.unit == "days":
            others = timedelta(days=self.count - 1)
            return (today - others, today) if self.which == "last" else (today, today + others)
        if self.unit == "week":
            monday = today - timedelta(days=today.weekday() + 7)
            return monday, monday + timedelta(days=6)
        if self.unit == "year":
            return date(today.year - 1, 1, 1), date(today.year - 1, 12, 31)
        first = today.replace(day=1)
        if self.which == "last":
            return (first - timedelta(days=1)).replace(day=1), first - timedelta(days=1)
        return first, (first + timedelta(days=31)).replace(day=1) - timedelta(days=1)


PERIODS = ("last week", "last month", "last year", "this month", "last 30 days", "next 7 days")


@dataclass(frozen=True)
class Format:
    """How a region writes numbers, dates and yes/no in data (spec 16.9)."""
    decimal: str = ","
    thousands: str = "."
    date: str = "DD.MM.YYYY"
    yes: str = "evet"
    no: str = "hayır"

    @property
    def date_order(self):
        return re.split(r"[./-]", self.date)

    @property
    def date_separator(self):
        return re.search(r"[./-]", self.date)[0]


TR = Format()


def kind_of(value):
    if value is None:
        return Kind.EMPTY
    if isinstance(value, bool):
        return Kind.BOOL
    if isinstance(value, Decimal):
        return Kind.NUMBER
    if isinstance(value, (date, RelativeDay, MonthEnd, Period)):
        return Kind.DATE
    if isinstance(value, str):
        return Kind.TEXT
    raise TypeError(f"not a Koştur value: {value!r}")


def fold(text):
    return text.translate(_FOLD).lower()


_FOLD = str.maketrans("İIı", "iii")
_BOOLS = {"yes": True, "evet": True, "no": False, "hayir": False}


def _calendar_day(text, fmt=TR):
    """The date, None if the text has no date form; ValueError if it is not a calendar day."""
    if m := re.fullmatch(r"([0-9]{4})-([0-9]{2})-([0-9]{2})", text):
        return date(*map(int, m.groups()))
    digits = {"DD": "[0-9]{1,2}", "MM": "[0-9]{1,2}", "YYYY": "[0-9]{4}"}
    pattern = re.escape(fmt.date_separator).join(f"(?P<{part}>{digits[part]})" for part in fmt.date_order)
    if m := re.fullmatch(pattern, text):
        return date(int(m["YYYY"]), int(m["MM"]), int(m["DD"]))
    return None


def _number(text):
    return NUMBERS.create_decimal(text)


def parse_literal(raw):
    """An unquoted literal in a task file (spec 3.4)."""
    if (known := _BOOLS.get(fold(raw))) is not None:
        return known
    if raw == "today":
        return RelativeDay(0)
    if m := re.fullmatch(r"([0-9]+) days ago", raw):
        if len(m[1]) > 9 or int(m[1]) > MAX_DAYS:
            raise SyntaxFault("K110", f"'{raw}' is not a date on the calendar.")
        return RelativeDay(int(m[1]))
    if m := re.fullmatch("last day of (last|this) month", raw):
        return MonthEnd(m[1])
    try:
        if (day := _calendar_day(raw)) is not None:
            return day
    except ValueError:
        raise SyntaxFault("K110", f"'{raw}' is not a date on the calendar.") from None
    if re.fullmatch(r"-?(0|[1-9][0-9]*)(\.[0-9]+)?", raw):
        return _number(raw)
    if re.fullmatch(r"-?[0-9.]*,[0-9]+|-?[0-9]{1,3}(\.[0-9]{3}){2,}", raw):
        fixed = raw.replace(".", "").replace(",", ".")
        fixed = re.sub(r"^(-?)\.", r"\g<1>0.", fixed)
        raise SyntaxFault("K109", f"Write '{fixed}' instead of '{raw}'; in a task the decimal sign is a point.")
    return raw


_NO_DAY = re.compile(r"(?:the\s+)?(?:(?:\w+\s+){1,2}day|start|beginning|middle|end)\s+of\s+"
                     r"(?:(?:the\s+)?(?:last|this|next|previous|current)|the)\s+(?:week|month|quarter|year)", re.IGNORECASE)


def refuse_other_days(raw):
    """Words that were meant as a day, such as `end of last month`, would silently be a text or a column."""
    if _NO_DAY.fullmatch(raw) and isinstance(parse_literal(raw), str):
        raise SyntaxFault("K203", f"'{raw}' is not a day that can be written. These can: today, 30 days ago, last day of last month, "
                                  f"last day of this month, 31.12.2026. If it is a text, write \"{raw}\"; if it is a column, [{raw}].")


def parse_period(raw):
    """The period after `in`, or None (spec 3.5)."""
    if raw in PERIODS[:4]:
        return Period(*raw.split())
    if not (m := re.fullmatch(r"(last|next) ([0-9]+) days", raw)) or not int(m[2][:20]):
        return None
    if len(m[2]) > 9 or int(m[2]) > MAX_DAYS:
        raise SyntaxFault("K110", f"'{raw}' goes beyond the calendar.")
    return Period(m[1], "days", int(m[2]))


def looks_like_thousands(raw):
    """`1.250` means 1.25 in a task, but may have been meant as 1250 (U03)."""
    return re.fullmatch(r"-?(0|[1-9][0-9]*)\.[0-9]{3}", raw) is not None


def other_spellings(value, raw):
    """Other ways to write the same unquoted literal, for a message (spec 8.3)."""
    if isinstance(value, bool):
        return ["yes", "evet"] if value else ["no", Format.no]
    if isinstance(value, Decimal):
        return [raw + end for end in ((".0",) if "." not in raw else ("0", "00")) if not looks_like_thousands(raw + end)]
    if isinstance(value, RelativeDay):
        return [f"{value.days} days ago", f"0{value.days} days ago"]
    if isinstance(value, MonthEnd):
        return []  # there is only one way to write it
    return [value.isoformat(), f"{value.day}.{value.month}.{value.year}", f"{value.day:02}.{value.month:02}.{value.year}"]


def read_text_cell(raw, fmt=TR):
    """A text cell of a data file (spec 7.3); NFC is applied by the caller."""
    text = raw.strip()
    if not text:
        return None
    words = {"yes": True, "no": False, fold(fmt.yes): True, fold(fmt.no): False}
    if (known := words.get(fold(text))) is not None:
        return known
    try:
        if (day := _calendar_day(text, fmt)) is not None:
            return day
    except ValueError:
        return text
    if re.fullmatch(r"0[0-9]+|[0-9]{16,}", text):
        return text
    thousands, decimal = re.escape(fmt.thousands), re.escape(fmt.decimal)
    if thousands and re.fullmatch(rf"-?[1-9][0-9]{{0,2}}({thousands}[0-9]{{3}})+({decimal}[0-9]+)?", text):
        return _number(text.replace(fmt.thousands, "").replace(fmt.decimal, "."))
    if re.fullmatch(rf"-?[0-9]+({decimal}[0-9]+)?", text):
        return _number(text.replace(fmt.decimal, "."))
    if re.fullmatch(r"-?[0-9]+\.[0-9]+", text):
        return _number(text)
    return text


def _plain(number):
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def rounded(value, places):
    """`rounded to` (spec 9.1): half up, away from zero. A number without more places stays as it is."""
    if value is None or places is None or value.as_tuple().exponent >= -places:
        return value
    wide = Context(prec=max(30, value.adjusted() + places + 3), rounding=ROUND_HALF_UP)
    return value.quantize(Decimal(1).scaleb(-places), context=wide) + 0  # + 0: never -0


def render(value, fmt=TR):
    """On screen, in templates and in `contains` (spec 6.4)."""
    if not isinstance(value, Decimal):
        return canonical(value, fmt)
    wide = Context(prec=max(30, value.adjusted() + 5), rounding=ROUND_HALF_UP)
    shown = value.quantize(Decimal("0.01"), context=wide)
    if shown == shown.to_integral_value():
        text = f"{int(shown):,}"
    else:
        text = f"{shown:,.2f}"
    return text.translate(str.maketrans({",": fmt.thousands, ".": fmt.decimal}))


def canonical(value, fmt=TR):
    """Full precision text, for files and text comparison (spec 6.4)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return fmt.yes if value else fmt.no
    if isinstance(value, Decimal):
        return _plain(value).replace(".", fmt.decimal)
    if isinstance(value, date):
        parts = {"DD": f"{value.day:02}", "MM": f"{value.month:02}", "YYYY": f"{value.year:04}"}
        return fmt.date_separator.join(parts[part] for part in fmt.date_order)
    return value


def key_text(value):
    """`once per` key in the history; does not depend on the Format (spec 13.3)."""
    return canonical(value, _KEYS)


_KEYS = Format(decimal=".", thousands="", date="YYYY-MM-DD", yes="yes", no="no")
