"""HTTPS for every download: certifi's certificates, because a bundled app cannot rely on the system's."""

from __future__ import annotations

import ssl
import urllib.request

import certifi

from magam import __version__

_CONTEXT = ssl.create_default_context(cafile=certifi.where())


def urlopen(url: str, timeout: float, accept: str = "*/*"):
    request = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": f"Magam/{__version__}"})
    return urllib.request.urlopen(request, timeout=timeout, context=_CONTEXT)
