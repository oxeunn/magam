"""What the calendar app can ask for and change. No HTTP here, so tests call it directly.

`App.handle(method, route, params)` is the whole surface. Reads return data,
writes change `watchlist.yaml` and return the new calendar state.
"""

from __future__ import annotations

import json
import os
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

from magam import conferences, homepage, impact, watchlist
from magam.conferences import Conference
from magam.impact import JournalMetric
from magam.model import Event, Kind

SEARCH_LIMIT = 200
WIDGET_PAST_DAYS = 45  # the calendar widget also shows this month's dates that have passed


class BadRequest(ValueError):
    pass


@dataclass
class App:
    watchlist_path: Path
    catalog: list[Conference]
    journals: list[JournalMetric]
    startup_warnings: tuple[str, ...] = ()
    clock: Callable[[], datetime] = lambda: datetime.now(UTC)
    find_homepage: Callable[[str], str] = lambda issn: ""
    widget_path: Path | None = None  # where the macOS widget reads the deadlines from
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def handle(self, method: str, route: str, params: dict) -> dict:
        with self._lock:
            if method == "GET" and route == "/api/state":
                return self.state()
            if method == "GET" and route == "/api/search":
                return self.search(str(params.get("kind", "")), str(params.get("field", "")), str(params.get("q", "")))
            if method == "GET" and route == "/api/journal":
                return self.journal(str(params.get("issn", "")).strip().upper())
            if method == "GET" and route == "/api/conference":
                return self.conference(str(params.get("key", "")))
            if method == "POST" and route in ("/api/watch", "/api/unwatch"):
                return self._watch(params, watched=route == "/api/watch")
            if method == "POST" and route == "/api/submitted":
                venue, on = str(params.get("venue", "")), bool(params.get("on"))
                return self._change(lambda raw: watchlist.with_submitted(raw, venue, on))
            if method == "POST" and route == "/api/event":
                return self._change(lambda raw: watchlist.with_event(raw, params))
            if method == "POST" and route == "/api/event/delete":
                return self._change(lambda raw: watchlist.without_event(raw, _int(params.get("index"))))
        raise BadRequest(f"알 수 없는 요청: {method} {route}")

    def state(self) -> dict:
        raw = watchlist.read_raw(self.watchlist_path)
        wl = watchlist.parse(raw)
        warnings = list(self.startup_warnings)
        watched = []
        for name in wl.conferences:
            found = conferences.resolve(name, self.catalog)
            if isinstance(found, str):
                warnings.append(found)
            else:
                watched.append(found)
        by_issn = self._by_issn()
        missing = [j for j in wl.journals if j.issn not in by_issn]
        warnings += [f"ISSN {j.issn} ({j.note or '메모 없음'}) 의 IF 데이터가 없습니다" for j in missing]
        now = self.clock()
        events = [
            {**_event(e, conference=c.key), "submitted": e.venue in wl.submitted}
            for c in watched for e in relevant(c.events, wl.submitted, now)
        ]
        events += [_event(e, index=i) for i, e in enumerate(wl.events)]
        return {
            "generated": _iso(datetime.now(UTC)),
            "warnings": warnings,
            "if_source": impact.SOURCE_NOTE,
            "events": events,
            "conferences": [_conference(c, wl.submitted, now) for c in watched],
            "submitted": sorted(wl.submitted),
            "journals": [{**_journal(by_issn.get(j.issn)), "issn": j.issn, "note": j.note} for j in wl.journals],
            "fields": {"conference": conferences.FIELDS, "journal": {k: k for k in impact.JOURNAL_FIELDS}},
        }

    def journal(self, issn: str) -> dict:
        """One journal with a link to open: its homepage when known, else a web search for its name."""
        metric = self._by_issn().get(issn)
        if metric is None:
            raise BadRequest(f"ISSN {issn} 저널이 데이터에 없습니다")
        wl = watchlist.load(self.watchlist_path)
        site = self.find_homepage(metric.issn or metric.eissn)
        return {
            **_journal(metric),
            "watched": bool({metric.issn, metric.eissn} & {j.issn for j in wl.journals}),
            "homepage": site,
            "link": site or homepage.search_url(metric.name),
        }

    def conference(self, key: str) -> dict:
        """Everything known about one conference: every edition and every date, TBD ones included."""
        found = next((c for c in self.catalog if c.key == key), None)
        if found is None:
            raise BadRequest(f"'{key}' 학회가 목록에 없습니다")
        wl = watchlist.load(self.watchlist_path)
        followed = {c.lower() for c in wl.conferences}
        editions = []
        for ed in reversed(found.editions):
            rows = [e for e in found.events if e.venue == ed.venue]
            rows.sort(key=lambda e: (e.when is None, e.when or datetime.min.replace(tzinfo=UTC)))
            editions.append({
                "venue": ed.venue, "link": ed.link, "place": ed.place, "held": ed.held, "source": ed.source,
                "submitted": ed.venue in wl.submitted,
                "dates": [
                    {"when": _iso(e.when) if e.when else None, "label": e.label, "note": e.note, "kind": e.kind.value,
                     "original": f"{e.when:%Y-%m-%d %H:%M} {e.tz_name}" if e.when else "TBD"}
                    for e in rows
                ],
            })
        return {
            **_conference(found, wl.submitted, self.clock()),
            "watched": found.key.lower() in followed or found.title.lower() in followed,
            "editions": editions,
        }

    def search(self, kind: str, field_id: str, text: str) -> dict:
        wl = watchlist.load(self.watchlist_path)
        if kind == "conference":
            followed = {c.lower() for c in wl.conferences}
            words = text.lower().split()
            hits = [
                c for c in self.catalog
                if (not field_id or c.field == field_id)
                and all(w in f"{c.key} {c.title} {c.description}".lower() for w in words)
            ]
            hits.sort(key=lambda c: (c.ccf_rank if c.ccf_rank in "ABC" else "Z", c.title.lower()))
            return {"total": len(hits), "results": [
                {**_conference(c, wl.submitted, self.clock()), "watched": c.key.lower() in followed or c.title.lower() in followed}
                for c in hits[:SEARCH_LIMIT]
            ]}
        if kind == "journal":
            followed = {j.issn for j in wl.journals}
            prefixes = impact.JOURNAL_FIELDS.get(field_id, [])
            total, found = impact.search(self.journals, prefixes, text, SEARCH_LIMIT)
            return {"total": total, "results": [
                {**_journal(j), "watched": bool({j.issn, j.eissn} & followed)} for j in found
            ]}
        raise BadRequest("kind 는 conference 또는 journal 이어야 합니다")

    def _watch(self, params: dict, watched: bool) -> dict:
        kind, key = str(params.get("kind", "")), str(params.get("key", "")).strip()
        if not key:
            raise BadRequest("key 가 필요합니다")
        if kind == "conference":
            if watched and not any(c.key == key for c in self.catalog):
                raise BadRequest(f"'{key}' 학회가 목록에 없습니다")
            return self._change(lambda raw: watchlist.with_conference(raw, key, watched))
        if kind == "journal":
            metric = self._by_issn().get(key.upper())
            note = (metric.abbr or metric.name) if metric else ""
            return self._change(lambda raw: watchlist.with_journal(raw, key, watched, note))
        raise BadRequest("kind 는 conference 또는 journal 이어야 합니다")

    def _change(self, edit) -> dict:
        try:
            watchlist.write_raw(self.watchlist_path, edit(watchlist.read_raw(self.watchlist_path)))
        except watchlist.WatchlistError as exc:
            raise BadRequest(str(exc)) from exc
        state = self.state()
        self.write_widget(state)
        return state

    def write_widget(self, state: dict | None = None) -> None:
        """Write the dates the calendar shows by default for the macOS widget: submission
        deadlines, every date of an edition marked submitted, and the operator's own events.
        Replaced in one step, so the widget never reads half a file."""
        if self.widget_path is None:
            return
        state = state or self.state()
        since = _iso(self.clock() - timedelta(days=WIDGET_PAST_DAYS))
        deadlines = [
            {k: e[k] for k in ("when", "venue", "label", "kind")}
            for e in sorted(state["events"], key=lambda e: e["when"])
            if e["when"] >= since and (e["kind"] == Kind.SUBMISSION.value or e.get("submitted") or e["index"] is not None)
        ]
        tmp = self.widget_path.with_name(self.widget_path.name + ".tmp")
        tmp.write_text(json.dumps({"generated": state["generated"], "deadlines": deadlines}, ensure_ascii=False),
                       encoding="utf-8")
        os.replace(tmp, self.widget_path)

    def _by_issn(self) -> dict[str, JournalMetric]:
        return {code.upper(): j for j in self.journals for code in (j.issn, j.eissn) if code}


def relevant(events: Iterable[Event], submitted: frozenset[str], now: datetime) -> list[Event]:
    """A conference's dated events, minus paper deadlines the operator can no longer meet.

    A paper deadline whose required abstract deadline has already passed is
    dropped unless the edition is marked submitted, because without the
    abstract the paper cannot be sent. Which kinds of date show by default is
    the page's choice (its legend), not decided here.
    """
    return [
        e for e in events
        if e.when is not None
        and (e.venue in submitted or e.requires is None or e.requires >= now)
    ]


def _conference(c: Conference, submitted: frozenset[str], now: datetime) -> dict:
    dated = sorted(relevant(c.events, submitted, now), key=lambda e: e.when or datetime.min)
    dated = [e for e in dated if e.kind is Kind.SUBMISSION or (e.venue in submitted and e.kind is not Kind.TRACK)]
    editions = sorted({e.venue for e in c.events if e.when and e.kind is Kind.SUBMISSION})
    return {
        "key": c.key,
        "title": c.title,
        "description": c.description,
        "field": c.field,
        "ccf": c.ccf_rank,
        "core": c.core_rank,
        "deadlines": [
            {"when": _iso(e.when), "label": e.label, "note": e.note, "venue": e.venue, "kind": e.kind.value}
            for e in dated[-12:] if e.when
        ],
        "edition": editions[-1] if editions else "",
        "link": next((ed.link for ed in reversed(c.editions) if ed.link), ""),
        "submitted": bool(editions) and editions[-1] in submitted,
    }


def _journal(j: JournalMetric | None) -> dict:
    if j is None:
        return {"name": "", "abbr": "", "issn": "", "impact_factor": None, "quartile": "-"}
    return {"name": j.name, "abbr": j.abbr, "issn": j.issn or j.eissn, "impact_factor": j.impact_factor, "quartile": j.jcr_quartile}


def _event(e: Event, conference: str = "", index: int | None = None) -> dict:
    assert e.when is not None
    return {
        "when": _iso(e.when),
        "original": f"{e.when:%m-%d %H:%M} {e.tz_name}".strip(),
        "venue": e.venue,
        "label": e.label,
        "note": e.note,
        "source": e.source.value,
        "kind": e.kind.value,
        "link": e.link,
        "conference": conference,
        "index": index,
    }


def _iso(when: datetime) -> str:
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _int(value: object) -> int:
    try:
        return int(str(value))
    except ValueError as exc:
        raise BadRequest("index 는 정수여야 합니다") from exc
