"""Journal impact factor lookup from the SQLite file bundled in PyPI `impact-factor`.

The package's Python code is never imported: its dependency `sql_manager`
imports numpy without declaring it. Only the data file is read.
"""

from __future__ import annotations

import importlib.util
import re
import sqlite3
from dataclasses import dataclass
from pathlib import Path

SOURCE_NOTE = "PyPI impact-factor 1.1.4 번들 데이터 (비공식 JCR 재배포본, 논문·지원서에는 JCR 원본 확인)"


@dataclass(frozen=True)
class JournalMetric:
    name: str
    abbr: str
    issn: str
    eissn: str
    impact_factor: float | None
    jcr_quartile: str


def default_db() -> Path:
    """The data file: copied beside this module in the packaged app, else read from the installed package."""
    bundled = Path(__file__).with_name("impact_factor.sqlite3")
    if bundled.exists():
        return bundled
    spec = importlib.util.find_spec("impact_factor")
    if spec is None or not spec.submodule_search_locations:
        raise FileNotFoundError("impact-factor 패키지가 설치되어 있지 않습니다: uv sync")
    return Path(next(iter(spec.submodule_search_locations))) / "data" / "impact_factor.sqlite3"


def lookup(db: Path, issns: list[str]) -> dict[str, JournalMetric]:
    """Map each requested ISSN (print or electronic) to its row. Missing ISSNs are absent."""
    out: dict[str, JournalMetric] = {}
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as conn:
        for issn in issns:
            row = conn.execute(
                "select journal, journal_abbr, issn, eissn, factor, jcr from factor "
                "where upper(issn) = ? or upper(eissn) = ? limit 1",
                (issn, issn),
            ).fetchone()
            if row:
                out[issn] = JournalMetric(
                    name=row[0], abbr=row[1] or "", issn=row[2] or "", eissn=row[3] or "",
                    impact_factor=_number(row[4]), jcr_quartile=row[5] or "-",
                )
    return out


def load_all(db: Path) -> list[JournalMetric]:
    """Every journal in the data file, highest impact factor first."""
    with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as conn:
        rows = conn.execute("select journal, journal_abbr, issn, eissn, factor, jcr from factor").fetchall()
    journals = [
        JournalMetric(name=r[0] or "", abbr=r[1] or "", issn=r[2] or "", eissn=r[3] or "",
                      impact_factor=_number(r[4]), jcr_quartile=r[5] or "-")
        for r in rows
    ]
    return sorted(journals, key=lambda j: -(j.impact_factor or 0.0))


_MINOR_WORDS = {"of", "and", "the", "on", "in", "for", "a", "an", "to"}


def acronym(title: str) -> str:
    """Initials of the title's main words: 'International Journal of Control Automation and Systems' -> 'ijcas'."""
    return "".join(w[0] for w in re.findall(r"[a-z]+", title.lower()) if w not in _MINOR_WORDS)


def search(journals: list[JournalMetric], prefixes: list[str], text: str, limit: int) -> tuple[int, list[JournalMetric]]:
    """(total matches, first `limit` of them), journals whose acronym was typed first.

    A journal matches when its title has a word starting with one of the field
    prefixes and every typed word is in its title, is its ISSN, or is part of
    its acronym (so 'IJCAS' and 'TPAMI' work). Word-start matching keeps
    'vision' from matching 'Cell Division'.
    """
    field = re.compile(r"\b(?:" + "|".join(re.escape(p) for p in prefixes) + ")", re.IGNORECASE) if prefixes else None
    words = [w.lower() for w in text.split()]
    exact: list[JournalMetric] = []
    rest: list[JournalMetric] = []
    for j in journals:
        title = f"{j.name} {j.abbr}"
        if field and not field.search(title):
            continue
        low, short = title.lower(), acronym(j.name)
        codes = (j.issn.lower(), j.eissn.lower())
        if all(w in low or w in codes or w == short or (len(w) >= 4 and w in short) for w in words):
            (exact if any(w == short for w in words) else rest).append(j)
    found = exact + rest
    return len(found), found[:limit]


JOURNAL_FIELDS = {
    "로보틱스": ["robot", "mechatron", "humanoid", "autonomous"],
    "컴퓨터 비전·영상": ["computer vision", "image", "imaging", "pattern", "visual"],
    "인공지능·머신러닝": ["artificial intelligence", "machine learning", "machine intelligence", "neural", "intelligent", "learning systems"],
    "제어·자동화": ["control", "automat", "cybernetic"],
    "신호·음성": ["signal", "speech", "audio", "acoustic"],
    "의공학·재활": ["biomedical", "medical imag", "bioengineer", "neural eng", "rehabilit", "biomech"],
    "HCI·햅틱": ["human-computer", "human computer", "interact", "haptic", "human factors"],
    "센서·계측": ["sensor", "instrument", "measurement"],
}


def _number(value: object) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(str(value))
    except ValueError:
        return None
