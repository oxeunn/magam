"""Magam: conference deadlines and journal impact factors on one calendar.

    magam               open the app window
    magam --no-window   serve on a free port, print the URL, run until Ctrl+C
    magam --check       start, fetch the page and the calendar once, and exit (packaging smoke test)
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import ssl
import sys
import threading
import urllib.request
from logging.handlers import RotatingFileHandler
from pathlib import Path

from magam import __version__, conferences, homepage, impact, server, update
from magam.app import App

EXTRA_CONFERENCES = Path(__file__).with_name("extra_conferences.yml")
logger = logging.getLogger("magam")


def data_dir() -> Path:
    """Where the watchlist, downloaded data, and logs live. MAGAM_HOME overrides it (tests, portable use)."""
    if override := os.environ.get("MAGAM_HOME"):
        return Path(override)
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Magam"
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Magam"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "magam"


def build_app(home: Path) -> App:
    """Fetch the latest conference dates, then load everything the calendar shows."""
    cache = home / "cache"
    try:
        stale = conferences.refresh(cache / "conference")
    except OSError as exc:  # first run without internet: open with the hand-checked conferences only
        logger.warning("conference download failed: %s", exc)
        stale = f"학회 데이터를 받지 못했습니다. 인터넷에 연결한 뒤 다시 여세요 ({exc})"
    app = App(
        watchlist_path=home / "watchlist.yaml",
        catalog=conferences.load_all(cache / "conference", EXTRA_CONFERENCES),
        journals=impact.load_all(impact.default_db()),
        startup_warnings=(stale,) if stale else (),
        find_homepage=lambda issn: homepage.lookup(issn, cache / "journal_homepages.json"),
        widget_path=home / "widget.json",
    )
    try:
        app.write_widget()
    except Exception:  # a broken watchlist is shown in the window; the widget keeps its last list
        logger.exception("could not write widget.json")
    return app


def start_server() -> tuple[object, App, str]:
    """Serve the calendar on a free port in background threads; return the server, the app, and the page URL."""
    home = data_dir()
    app = build_app(home)
    httpd, token = server.make_server(app)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    update.start(home / "updates", lambda: None)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/#{token}"
    logger.info("magam %s serving on port %s, data in %s", __version__, httpd.server_address[1], home)
    return httpd, app, url


def open_window(url: str) -> None:
    import webview  # imported here so --check runs without a window

    try:
        screen = webview.screens[0]
    except Exception:  # no screen information on this platform: use the defaults below
        screen = None
    width = min(1440, int(screen.width * 0.94)) if screen else 1440
    height = min(900, int(screen.height * 0.88)) if screen else 900
    window = webview.create_window("Magam", url, width=width, height=height, min_size=(720, 480), text_select=True)
    update.close_window = window.destroy
    webview.start(_use_bundle_icon if sys.platform == "darwin" else None)


def _use_bundle_icon() -> None:
    """Show the app's icon in the Dock rather than the Python one."""
    try:
        from AppKit import NSApplication, NSImage
        from PyObjCTools import AppHelper

        icon = Path(sys.executable).resolve().parent.parent / "Resources" / "AppIcon.icns"
        if icon.exists():
            image = NSImage.alloc().initWithContentsOfFile_(str(icon))
            AppHelper.callAfter(NSApplication.sharedApplication().setApplicationIconImage_, image)
    except Exception:  # cosmetic only
        logger.debug("could not set the Dock icon", exc_info=True)


def check() -> int:
    """Smoke test for packaged builds: the page and the calendar answer, and downloads pass TLS."""
    import webview  # noqa: F401  # the window toolkit must be bundled too

    httpd, app, url = start_server()
    base, token = url.split("/#")
    with urllib.request.urlopen(base + "/", timeout=10) as resp:
        page = resp.read().decode()
    request = urllib.request.Request(base + "/api/state", headers={"X-Token": token})
    with urllib.request.urlopen(request, timeout=10) as resp:
        state = json.load(resp)
    httpd.shutdown()
    problems = []
    if "<title>Magam</title>" not in page:
        problems.append("the page is wrong")
    if app.startup_warnings:  # a certificate failure here means certifi was not bundled
        problems.append(f"conference download failed: {app.startup_warnings[0]}")
    if len(app.journals) < 1000 or "fields" not in state:
        problems.append(f"journal data missing ({len(app.journals)} journals)")
    try:
        found = update.fetch()
        note = f"update check ok (newer: {found['version'] if found else 'none'})"
    except ssl.SSLCertVerificationError as exc:
        problems.append(f"update check failed certificate verification: {exc}")
        note = ""
    except OSError as exc:
        note = f"update check skipped, no network: {exc}"
    verdict = "FAILED: " + "; ".join(problems) if problems else "ok"
    print(f"magam {__version__} check {verdict}; {len(app.catalog)} conferences, {len(app.journals)} journals; {note}",
          flush=True)
    return 1 if problems else 0


def setup_logging() -> None:
    log_dir = data_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    handlers: list[logging.Handler] = [RotatingFileHandler(log_dir / "magam.log", maxBytes=1_000_000,
                                                           backupCount=2, encoding="utf-8")]
    if sys.stderr is not None:  # None in a windowed build
        handlers.append(logging.StreamHandler())
    level = logging.DEBUG if os.environ.get("MAGAM_DEBUG") else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s %(message)s", handlers=handlers)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="magam", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version=__version__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-window", action="store_true", help="serve and print the URL instead of opening a window")
    mode.add_argument("--check", action="store_true", help="smoke test: serve, fetch once, exit")
    # macOS passes -psn_... to apps opened from Finder on older versions; ignore what we do not know.
    args, _ = parser.parse_known_args(argv)
    setup_logging()
    if args.check:
        return check()
    try:
        httpd, _, url = start_server()
    except Exception:
        logger.exception("startup failed")
        raise
    try:
        if args.no_window:
            print(url, flush=True)
            threading.Event().wait()
        else:
            open_window(url)
    except KeyboardInterrupt:
        pass
    except Exception:
        logger.exception("the window failed")
        raise
    finally:
        httpd.shutdown()
        update.apply_if_ready()  # a downloaded update installs as the app quits
    return 0
