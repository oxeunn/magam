"""The watchlist file: what the operator follows. Every input check lives here.

The app owns `watchlist.yaml` and rewrites it on each change, so comments in
the file do not survive. Shape:

    conferences: [cvpr, iros]            # ccf-deadlines file stems
    journals:
      - {issn: 1552-3098, note: T-RO}
    submitted: [ICRA 2027]               # editions the operator sent a paper to
    events:                              # free-form dated items
      - {name: "SI on X", date: 2027-03-31, venue: T-RO, timezone: AoE, kind: submission}
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from magam.model import Event, Kind, Source, parse_when

KEYS = ("conferences", "journals", "events", "submitted")


class WatchlistError(ValueError):
    pass


class _TextDates(yaml.SafeLoader):
    """SafeLoader that keeps dates as text, so parse_when reports bad ones with their location."""


_TextDates.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in rules if tag != "tag:yaml.org,2002:timestamp"]
    for ch, rules in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


@dataclass(frozen=True)
class Journal:
    issn: str
    note: str


@dataclass(frozen=True)
class Watchlist:
    conferences: tuple[str, ...]
    journals: tuple[Journal, ...]
    events: tuple[Event, ...]
    submitted: frozenset[str]


def read_raw(path: Path) -> dict:
    """The file as plain data. A missing file is an empty watchlist."""
    if not path.exists():
        return {}
    try:
        raw = yaml.load(path.read_text(encoding="utf-8"), Loader=_TextDates) or {}
    except yaml.YAMLError as exc:
        raise WatchlistError(f"{path}: YAML 문법 오류\n{exc}") from exc
    if not isinstance(raw, dict):
        raise WatchlistError("watchlist 최상위는 conferences/journals/events 키를 가진 매핑이어야 합니다")
    return raw


def write_raw(path: Path, raw: dict) -> None:
    """Validate, then replace the file in one step so a crash cannot leave half a file."""
    parse(raw)
    text = yaml.safe_dump({k: raw.get(k) or [] for k in KEYS}, allow_unicode=True, sort_keys=False)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load(path: Path) -> Watchlist:
    return parse(read_raw(path))


def parse(raw: dict) -> Watchlist:
    unknown = set(raw) - set(KEYS)
    if unknown:
        raise WatchlistError(f"알 수 없는 키: {sorted(unknown)}")
    return Watchlist(
        conferences=tuple(str(c).strip() for c in _list(raw, "conferences")),
        journals=tuple(_journal(j, i) for i, j in enumerate(_list(raw, "journals"))),
        events=tuple(_event(e, f"events[{i}]") for i, e in enumerate(_list(raw, "events"))),
        submitted=frozenset(str(v).strip() for v in _list(raw, "submitted")),
    )


def with_conference(raw: dict, key: str, watched: bool) -> dict:
    """A copy of raw with the conference followed or not. Following twice changes nothing."""
    others = [c for c in _list(raw, "conferences") if str(c).strip().lower() != key.lower()]
    return {**raw, "conferences": [*others, key] if watched else others}


def with_journal(raw: dict, issn: str, watched: bool, note: str = "") -> dict:
    issn = issn.strip().upper()
    others = [j for j in _list(raw, "journals") if str(j.get("issn", "")).strip().upper() != issn]
    entry = {"issn": issn, **({"note": note} if note else {})}
    return {**raw, "journals": [*others, entry] if watched else others}


def with_submitted(raw: dict, venue: str, submitted: bool) -> dict:
    """Mark one conference edition, named like 'ICRA 2027', as submitted to or not."""
    venue = venue.strip()
    if not venue:
        raise WatchlistError("venue 가 필요합니다")
    others = [v for v in _list(raw, "submitted") if str(v).strip() != venue]
    return {**raw, "submitted": [*others, venue] if submitted else others}


def with_event(raw: dict, event: dict) -> dict:
    entry = {k: str(v).strip() for k, v in event.items() if k in ("name", "date", "venue", "timezone", "link", "kind") and str(v).strip()}
    _event(entry, "새 일정")
    return {**raw, "events": [*_list(raw, "events"), entry]}


def without_event(raw: dict, index: int) -> dict:
    events = _list(raw, "events")
    if not 0 <= index < len(events):
        raise WatchlistError(f"events[{index}] 가 없습니다")
    return {**raw, "events": events[:index] + events[index + 1:]}


def _list(raw: dict, key: str) -> list:
    value = raw.get(key) or []
    if not isinstance(value, list):
        raise WatchlistError(f"{key} 는 목록이어야 합니다")
    return value


def _journal(raw: object, i: int) -> Journal:
    if not isinstance(raw, dict) or not str(raw.get("issn") or "").strip():
        raise WatchlistError(f"journals[{i}]: issn 이 필요합니다")
    return Journal(issn=str(raw["issn"]).strip().upper(), note=str(raw.get("note") or ""))


def _event(raw: object, where: str) -> Event:
    if not isinstance(raw, dict) or not str(raw.get("name") or "").strip():
        raise WatchlistError(f"{where}: name 이 필요합니다")
    if "date" not in raw:
        raise WatchlistError(f"{where}: date 가 필요합니다")
    tz_name = str(raw.get("timezone") or "KST")
    try:
        when = parse_when(raw["date"], tz_name)
    except ValueError as exc:
        raise WatchlistError(f"{where}: {exc}") from exc
    if when is None:
        raise WatchlistError(f"{where}: date 가 비어 있습니다")
    try:
        kind = Kind(str(raw.get("kind") or Kind.OTHER.value))
    except ValueError as exc:
        raise WatchlistError(f"{where}: kind 는 {[k.value for k in Kind]} 중 하나여야 합니다") from exc
    return Event(
        when=when,
        venue=str(raw.get("venue") or ""),
        label=str(raw["name"]),
        source=Source.EVENT,
        link=str(raw.get("link") or ""),
        tz_name=tz_name,
        kind=kind,
    )
