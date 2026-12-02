"""Serve the calendar page to the app window.

Bound to 127.0.0.1. Every API call must carry the session token, so another
page open in a browser cannot read or change the watchlist.
"""

from __future__ import annotations

import json
import logging
import secrets
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qsl, urlsplit

from magam import __version__, update
from magam.app import App, BadRequest

logger = logging.getLogger(__name__)


def make_server(app: App, port: int = 0) -> tuple[ThreadingHTTPServer, str]:
    """The server and the token its page must send."""
    token = secrets.token_urlsafe(24)
    page = resources.files("magam").joinpath("app.html").read_bytes()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            url = urlsplit(self.path)
            if url.path == "/":
                self._send(200, page, "text/html; charset=utf-8")
            else:
                self._api("GET", url.path, dict(parse_qsl(url.query)))

        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length") or 0)
            try:
                params = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._json(400, {"error": "JSON 이 아닙니다"})
            self._api("POST", urlsplit(self.path).path, params if isinstance(params, dict) else {})

        def _api(self, method: str, route: str, params: dict) -> None:
            if not secrets.compare_digest(self.headers.get("X-Token") or "", token):
                return self._json(403, {"error": "token"})
            try:
                self._json(200, self._route(method, route, params))
            except BadRequest as exc:
                self._json(400, {"error": str(exc)})
            except Exception:
                logger.exception("%s %s failed", method, route)
                self._json(500, {"error": "내부 오류입니다. 로그 폴더의 magam.log 를 확인하세요"})

        def _route(self, method: str, route: str, params: dict) -> dict:
            if method == "GET" and route == "/api/update":
                return {"version": __version__, "update": update.latest, "checking": update.checking}
            if method == "POST" and route == "/api/update/check":
                update.check_now()
                return {"ok": True}
            if method == "POST" and route == "/api/update/restart":
                try:
                    update.restart_now()
                except RuntimeError as exc:
                    raise BadRequest(str(exc)) from exc
                return {"ok": True}
            if method == "POST" and route == "/api/open":
                # The window has no tabs; links open in the default browser.
                url = str(params.get("url", ""))
                if not url.startswith(("https://", "http://")):
                    raise BadRequest("http(s) 주소만 열 수 있습니다")
                webbrowser.open(url)
                return {"ok": True}
            return app.handle(method, route, params)

        def _json(self, status: int, body: dict) -> None:
            self._send(status, json.dumps(body, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, fmt: str, *args: object) -> None:
            logger.debug(fmt, *args)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler), token
