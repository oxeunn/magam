"""Find a journal's website from its ISSN, through OpenAlex, and remember the answer.

Only the ISSN leaves the machine. A failed lookup returns "" and is not
cached, so the next click tries again.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from urllib.parse import quote

from magam import net

logger = logging.getLogger(__name__)

API = "https://api.openalex.org/sources/issn:{issn}?select=homepage_url"
TIMEOUT_S = 6


def search_url(name: str) -> str:
    """A web search for the journal, used when no homepage is known."""
    return "https://www.google.com/search?q=" + quote(f'"{name}" journal')


def lookup(issn: str, cache_file: Path) -> str:
    known = _read(cache_file)
    if issn in known:
        return known[issn]
    try:
        with net.urlopen(API.format(issn=quote(issn)), timeout=TIMEOUT_S) as resp:
            url = str(json.load(resp).get("homepage_url") or "")
    except (OSError, ValueError) as exc:
        logger.info("homepage lookup for %s failed: %s", issn, exc)
        return ""
    if not url.startswith(("https://", "http://")):
        url = ""
    known[issn] = url
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(json.dumps(known, indent=1, sort_keys=True), encoding="utf-8")
    return url


def _read(cache_file: Path) -> dict[str, str]:
    try:
        data = json.loads(cache_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}
