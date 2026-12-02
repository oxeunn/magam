"""Conference deadlines from the ccfddl/ccf-deadlines data set."""

from __future__ import annotations

import io
import shutil
import tarfile
from dataclasses import dataclass, replace
from pathlib import Path

import yaml

from magam import net
from magam.model import Event, Kind, Source, parse_when

TARBALL_URL = "https://codeload.github.com/ccfddl/ccf-deadlines/tar.gz/refs/heads/main"
FIELDS = {
    "RO": "로보틱스·제어",
    "AI": "인공지능·비전",
    "CG": "그래픽스·멀티미디어",
    "HI": "HCI·유비쿼터스",
    "DB": "데이터베이스·데이터마이닝",
    "DS": "아키텍처·병렬·스토리지",
    "NW": "네트워크",
    "SC": "보안",
    "SE": "소프트웨어공학·시스템",
    "CT": "계산 이론",
    "MX": "융합·신흥",
}
ROBOTICS_IN_CCF = {"icra", "iros", "rss", "corl"}
LABELS = {
    "abstract_deadline": ("Abstract deadline", Kind.SUBMISSION),
    "deadline": ("Paper deadline", Kind.SUBMISSION),
    "rebuttal_deadline": ("Rebuttal deadline", Kind.REVIEW),
    "decision_deadline": ("Decision notification", Kind.NOTIFICATION),
    "camera_ready_deadline": ("Camera-ready deadline", Kind.CAMERA_READY),
    "registration_deadline": ("Registration deadline", Kind.REGISTRATION),
}
TRACK_SUFFIX = {
    "abstract_deadline": "abstract deadline",
    "deadline": "deadline",
    "rebuttal_deadline": "rebuttal deadline",
    "decision_deadline": "notification",
    "camera_ready_deadline": "camera-ready deadline",
    "registration_deadline": "registration deadline",
}


@dataclass(frozen=True)
class Edition:
    """One year of a conference: where and when it is held, and where its dates were read."""

    venue: str
    link: str
    place: str
    held: str
    source: str


@dataclass(frozen=True)
class Conference:
    key: str
    title: str
    description: str
    field: str
    ccf_rank: str
    core_rank: str
    events: tuple[Event, ...]
    editions: tuple[Edition, ...] = ()


def refresh(cache: Path) -> str | None:
    """Replace the cached conference/ folder with a fresh download.

    Returns a warning instead of raising when the download fails and an older
    copy is still there, so the board opens offline.
    """
    try:
        with net.urlopen(TARBALL_URL, timeout=60) as resp:
            data = resp.read()
    except OSError as exc:
        if any(cache.rglob("*.yml")):
            return f"학회 데이터를 새로 받지 못해 마지막으로 받은 데이터를 씁니다 ({exc})"
        raise
    fresh = cache.with_name(cache.name + ".new")
    shutil.rmtree(fresh, ignore_errors=True)
    fresh.mkdir(parents=True)
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        members = [m for m in tar.getmembers() if "/conference/" in m.name and m.name.endswith(".yml")]
        for m in members:
            m.name = m.name.split("/conference/", 1)[1]
        tar.extractall(fresh, members=members, filter="data")
    shutil.rmtree(cache, ignore_errors=True)
    fresh.rename(cache)
    return None


def load_all(root: Path, extra: Path | None = None) -> list[Conference]:
    """Every conference in the ccf-deadlines folder, plus the hand-checked ones in `extra`.

    `extra` is one YAML file in the same format, keyed by `dblp`. An edition
    listed there replaces the ccf-deadlines edition of the same year, because
    it also carries registration and camera-ready dates.
    """
    found: dict[str, Conference] = {}
    for path in sorted(root.rglob("*.yml")):
        if path.name == "types.yml":
            continue
        for rec in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            conf = _conference(path.stem, rec)
            found[conf.key] = replace(conf, field="RO") if conf.key in ROBOTICS_IN_CCF else conf
    if extra is not None and extra.exists():
        for rec in yaml.safe_load(extra.read_text(encoding="utf-8")) or []:
            conf = _conference(str(rec["dblp"]), rec)
            old = found.get(conf.key)
            if old is not None:
                venues = {e.venue for e in conf.events}
                kept = tuple(e for e in old.events if e.venue not in venues)
                older = tuple(ed for ed in old.editions if ed.venue not in venues)
                conf = replace(conf, events=kept + conf.events, editions=older + conf.editions,
                               ccf_rank=old.ccf_rank, core_rank=old.core_rank)
            found[conf.key] = conf
    return list(found.values())


def _conference(key: str, rec: dict) -> Conference:
    title = str(rec["title"])
    events = []
    editions = []
    for edition in rec.get("confs") or []:
        tz_name = str(edition.get("timezone") or "AoE")
        venue = f"{title} {edition.get('year', '')}".strip()
        editions.append(Edition(
            venue=venue,
            link=str(edition.get("link") or ""),
            place=str(edition.get("place") or ""),
            held=str(edition.get("date") or ""),
            source=str(edition.get("source") or ""),
        ))
        for step in edition.get("timeline") or []:
            note = str(step.get("comment") or "")
            abstract = parse_when(step.get("abstract_deadline"), tz_name)
            # A step that names a `track` is not the main paper track: a journal
            # paper transfer, late-breaking results, a session proposal.
            track = str(step.get("track") or "")
            for field, (label, kind) in LABELS.items():
                if field not in step:
                    continue
                events.append(Event(
                    when=parse_when(step[field], tz_name),
                    venue=venue,
                    label=f"{track} {TRACK_SUFFIX[field]}" if track else label,
                    note=note,
                    source=Source.CONFERENCE,
                    link=str(edition.get("link") or ""),
                    tz_name=tz_name,
                    kind=Kind.TRACK if track else kind,
                    requires=abstract if field == "deadline" and not track else None,
                ))
    rank = rec.get("rank") or {}
    return Conference(
        key=key,
        title=title,
        description=str(rec.get("description") or ""),
        field=str(rec.get("sub") or ""),
        ccf_rank=str(rank.get("ccf") or "-"),
        core_rank=str(rank.get("core") or "-"),
        events=tuple(events),
        editions=tuple(editions),
    )


def resolve(name: str, catalog: list[Conference]) -> Conference | str:
    """Find a watched conference by file stem, then by title. A str result is the warning."""
    wanted = name.strip().lower()
    by_key = [c for c in catalog if c.key.lower() == wanted]
    if len(by_key) == 1:
        return by_key[0]
    by_title = [c for c in catalog if c.title.lower() == wanted]
    if len(by_title) == 1:
        return by_title[0]
    if by_title:
        keys = ", ".join(c.key for c in by_title)
        return f"'{name}' 이 여러 학회와 맞습니다. 다음 중 하나로 적어주세요: {keys}"
    return f"'{name}' 학회를 ccf-deadlines 에서 찾지 못했습니다"
