"""Core types and time rules shared by every source."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta, timezone, tzinfo
from enum import Enum
from zoneinfo import ZoneInfo

KST = timezone(timedelta(hours=9), "KST")

_FIXED = {
    "AOE": timezone(timedelta(hours=-12), "AoE"),
    "UTC": UTC,
    "GMT": UTC,
    "KST": KST,
}
_REGIONAL = {
    "PT": "America/Los_Angeles",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "ET": "America/New_York",
    "CET": "Europe/Paris",
}
_OFFSET = re.compile(r"(?:UTC|GMT)\s*([+-])\s*(\d{1,2})(?::?(\d\d))?")


class Kind(Enum):
    """What a date asks of the operator. The calendar colours and filters by this."""

    SUBMISSION = "submission"
    REGISTRATION = "registration"
    CAMERA_READY = "camera-ready"
    REVIEW = "review"
    NOTIFICATION = "notification"
    TRACK = "track"
    OTHER = "other"


class Source(Enum):
    CONFERENCE = "학회"
    EVENT = "내 일정"


@dataclass(frozen=True)
class Event:
    when: datetime | None
    venue: str
    label: str
    source: Source
    link: str = ""
    tz_name: str = ""
    kind: Kind = Kind.OTHER
    requires: datetime | None = None
    note: str = ""


def parse_tz(name: str) -> tzinfo:
    """Map a deadline timezone label such as 'AoE', 'UTC-8' or 'PT' to a tzinfo."""
    key = name.strip()
    if key.upper() in _FIXED:
        return _FIXED[key.upper()]
    if key.upper() in _REGIONAL:
        return ZoneInfo(_REGIONAL[key.upper()])
    m = _OFFSET.fullmatch(key.upper())
    if m:
        sign = -1 if m.group(1) == "-" else 1
        delta = timedelta(hours=int(m.group(2)), minutes=int(m.group(3) or 0))
        return timezone(sign * delta, key)
    try:
        return ZoneInfo(key)
    except (KeyError, ValueError) as exc:
        raise ValueError(f"unknown timezone {name!r}") from exc


def parse_when(value: object, tz_name: str) -> datetime | None:
    """A deadline value as an aware datetime, or None when it is 'TBD' or empty.

    A bare date means the end of that day, which is how calls for papers read.
    """
    if value is None:
        return None
    if isinstance(value, datetime):
        naive = value.replace(tzinfo=None)
    elif isinstance(value, date):
        naive = datetime.combine(value, time(23, 59, 59))
    else:
        text = str(value).strip()
        if not text or text.upper() == "TBD":
            return None
        try:
            naive = datetime.fromisoformat(text)
        except ValueError as exc:
            raise ValueError(f"unreadable date {text!r}") from exc
        if len(text) <= 10:
            naive = datetime.combine(naive.date(), time(23, 59, 59))
        naive = naive.replace(tzinfo=None)
    return naive.replace(tzinfo=parse_tz(tz_name))


def days_left(when: datetime, now: datetime) -> int:
    """Calendar days between now and when, both read in KST."""
    return (when.astimezone(KST).date() - now.astimezone(KST).date()).days
