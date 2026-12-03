import json
import sqlite3
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from magam import cli, conferences, homepage, impact, server, watchlist
from magam.app import App, BadRequest
from magam.model import parse_when

CVPR = """\
- title: CVPR
  description: Computer Vision and Pattern Recognition
  sub: AI
  rank: {ccf: A, core: A*, thcpl: A}
  dblp: cvpr
  confs:
    - year: 2099
      id: cvpr99
      link: https://cvpr.example/2099
      timeline:
        - abstract_deadline: '2098-11-10 23:59:59'
          deadline: '2098-12-01 23:59:59'
          rebuttal_deadline: TBD
      timezone: AoE
      date: June 2099
      place: Seattle
"""
SIGMOD = """\
- title: SIGMOD
  description: Conference on Management of Data
  sub: DB
  rank: {ccf: A, core: A*, thcpl: A}
  dblp: sigmod
  confs: []
"""
JOURNALS = [
    ("1", 11.1, "Q1", "IEEE Transactions on Robotics", "IEEE Trans Robot", "1552-3098", "1941-0468", "Q1"),
    ("2", 25.5, "Q1", "Science Robotics", "Sci Robot", "2470-9476", "2470-9476", "Q1"),
    ("3", 4.9, "Q2", "Cell Division", "Cell Div", "1747-1028", "1747-1028", "Q2"),
    ("4", 10.3, "Q1", "International Journal of Computer Vision", "Int J Comput Vis", "0920-5691", "1573-1405", "Q1"),
]


@pytest.fixture()
def app(tmp_path: Path) -> App:
    root = tmp_path / "conference"
    (root / "AI").mkdir(parents=True)
    (root / "DB").mkdir()
    (root / "AI" / "cvpr.yml").write_text(CVPR, encoding="utf-8")
    (root / "DB" / "sigmod.yml").write_text(SIGMOD, encoding="utf-8")
    (root / "types.yml").write_text("- sub: AI\n", encoding="utf-8")
    db = tmp_path / "if.sqlite3"
    with sqlite3.connect(db) as conn:
        conn.execute("create table factor (nlm_id, factor, jcr, journal, journal_abbr, issn, eissn, zky)")
        conn.executemany("insert into factor values (?,?,?,?,?,?,?,?)", JOURNALS)
    return App(tmp_path / "watchlist.yaml", conferences.load_all(root), impact.load_all(db))


def search(app: App, **params: str) -> list[dict]:
    return app.handle("GET", "/api/search", params)["results"]


def test_adding_a_conference_puts_its_deadlines_on_the_calendar(app):
    assert app.handle("GET", "/api/state", {})["events"] == []
    state = app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    paper = next(e for e in state["events"] if e["label"] == "Paper deadline")
    # 2098-12-01 23:59:59 AoE (UTC-12) is 2098-12-02 11:59:59 UTC.
    assert paper["when"] == "2098-12-02T11:59:59Z"
    assert paper["venue"] == "CVPR 2099" and paper["kind"] == "submission"
    assert all(not e["label"].startswith("Rebuttal") for e in state["events"]), "a TBD deadline has no day to sit on"
    assert watchlist.load(app.watchlist_path).conferences == ("cvpr",)


def test_adding_twice_then_removing_leaves_nothing(app):
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    assert watchlist.load(app.watchlist_path).conferences == ("cvpr",)
    state = app.handle("POST", "/api/unwatch", {"kind": "conference", "key": "cvpr"})
    assert state["events"] == [] and state["conferences"] == []


def test_conference_search_filters_by_field_and_text_and_marks_followed(app):
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    assert {r["key"]: r["watched"] for r in search(app, kind="conference")} == {"cvpr": True, "sigmod": False}
    assert [r["key"] for r in search(app, kind="conference", field="DB")] == ["sigmod"]
    assert [r["key"] for r in search(app, kind="conference", q="pattern vision")] == ["cvpr"]


def test_journal_field_search_matches_word_starts_and_sorts_by_impact_factor(app):
    assert [r["name"] for r in search(app, kind="journal", field="로보틱스")] == ["Science Robotics", "IEEE Transactions on Robotics"]
    vision = [r["name"] for r in search(app, kind="journal", field="컴퓨터 비전·영상")]
    assert vision == ["International Journal of Computer Vision"], "'Cell Division' is not a vision journal"
    assert search(app, kind="journal", q="1941-0468")[0]["name"] == "IEEE Transactions on Robotics"
    everything = app.handle("GET", "/api/search", {"kind": "journal"})
    assert everything["total"] == 4 and everything["results"][0]["name"] == "Science Robotics", "no filter lists every journal, best first"


def test_journal_is_found_by_its_acronym(app):
    assert [r["name"] for r in search(app, kind="journal", q="IJCV")] == ["International Journal of Computer Vision"]
    assert search(app, kind="journal", q="itr")[0]["name"] == "IEEE Transactions on Robotics"


def test_followed_journal_shows_impact_factor_and_can_be_removed(app):
    state = app.handle("POST", "/api/watch", {"kind": "journal", "key": "1552-3098"})
    assert state["journals"] == [{
        "name": "IEEE Transactions on Robotics", "abbr": "IEEE Trans Robot", "issn": "1552-3098",
        "impact_factor": 11.1, "quartile": "Q1", "note": "IEEE Trans Robot",
    }]
    assert search(app, kind="journal", q="robotics")[1]["watched"] is True
    assert app.handle("POST", "/api/unwatch", {"kind": "journal", "key": "1552-3098"})["journals"] == []


def test_own_event_lands_on_its_kst_day_and_can_be_deleted(app):
    state = app.handle("POST", "/api/event", {"name": "draft", "date": "2098-12-11", "venue": "T-RO 특집호"})
    (event,) = state["events"]
    # End of 2098-12-11 in KST is 14:59:59 UTC the same day.
    assert (event["when"], event["venue"], event["index"]) == ("2098-12-11T14:59:59Z", "T-RO 특집호", 0)
    timed = app.handle("POST", "/api/event", {"name": "call", "date": "2098-12-11 09:30:00"})
    assert timed["events"][1]["when"] == "2098-12-11T00:30:00Z"
    assert [e["label"] for e in app.handle("POST", "/api/event/delete", {"index": 0})["events"]] == ["call"]


@pytest.mark.parametrize("route, params, message", [
    ("/api/event", {"name": "x", "date": "2098-13-40"}, "unreadable date"),
    ("/api/event", {"name": "", "date": "2098-01-01"}, "name 이 필요합니다"),
    ("/api/event/delete", {"index": 5}, "가 없습니다"),
    ("/api/watch", {"kind": "conference", "key": "nope"}, "목록에 없습니다"),
])
def test_bad_changes_are_refused_and_the_file_is_untouched(app, route, params, message):
    app.handle("POST", "/api/event", {"name": "keep", "date": "2098-01-01"})
    before = app.watchlist_path.read_text(encoding="utf-8")
    with pytest.raises(BadRequest, match=message):
        app.handle("POST", route, params)
    assert app.watchlist_path.read_text(encoding="utf-8") == before


def test_hand_edited_typo_is_shown_as_a_warning_not_a_crash(app):
    app.watchlist_path.write_text("conferences: [cvrp]\njournals:\n  - issn: 0000-0000\n", encoding="utf-8")
    warnings = app.handle("GET", "/api/state", {})["warnings"]
    assert any("cvrp" in w for w in warnings) and any("0000-0000" in w for w in warnings)


def test_pt_follows_daylight_saving():
    summer, winter = parse_when("2027-07-01 12:00:00", "PT"), parse_when("2027-01-15 12:00:00", "PT")
    assert summer is not None and summer.utcoffset() == timedelta(hours=-7)
    assert winter is not None and winter.utcoffset() == timedelta(hours=-8)


def test_offline_refresh_keeps_saved_data_and_fails_without_it(tmp_path, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise urllib.error.URLError("no network")
    monkeypatch.setattr(conferences.net, "urlopen", refuse)
    cache = tmp_path / "conference"
    with pytest.raises(OSError):
        conferences.refresh(cache)
    (cache / "AI").mkdir(parents=True)
    (cache / "AI" / "cvpr.yml").write_text(CVPR, encoding="utf-8")
    assert "마지막으로 받은 데이터" in (conferences.refresh(cache) or "")
    assert [c.key for c in conferences.load_all(cache)] == ["cvpr"]


def test_server_serves_the_page_and_refuses_calls_without_the_token(app):
    httpd, token = server.make_server(app)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    headers = {"X-Token": token, "Content-Type": "application/json"}
    try:
        assert b"<title>Magam</title>" in urllib.request.urlopen(f"{base}/").read()
        with pytest.raises(urllib.error.HTTPError) as denied:
            urllib.request.urlopen(f"{base}/api/state")
        assert denied.value.code == 403
        add = urllib.request.Request(f"{base}/api/watch", data=json.dumps({"kind": "conference", "key": "cvpr"}).encode(), headers=headers)
        assert json.load(urllib.request.urlopen(add))["conferences"][0]["key"] == "cvpr"
        bad = urllib.request.Request(f"{base}/api/watch", data=b'{"kind":"conference","key":"nope"}', headers=headers)
        with pytest.raises(urllib.error.HTTPError) as refused:
            urllib.request.urlopen(bad)
        assert refused.value.code == 400
        script = urllib.request.Request(f"{base}/api/open", data=b'{"url":"javascript:alert(1)"}', headers=headers)
        with pytest.raises(urllib.error.HTTPError) as not_a_site:
            urllib.request.urlopen(script)
        assert not_a_site.value.code == 400, "only web addresses are handed to the browser"
    finally:
        httpd.shutdown()


EXTRA = """\
- title: CVPR
  description: Computer Vision and Pattern Recognition
  sub: AI
  rank: {ccf: N, core: N}
  dblp: cvpr
  confs:
    - year: 2099
      id: cvpr99
      link: https://cvpr.example/2099
      timeline:
        - deadline: '2098-12-01 23:59:59'
          registration_deadline: '2099-04-15 23:59:59'
          camera_ready_deadline: '2099-03-20 23:59:59'
      timezone: AoE
- title: Humanoids
  description: IEEE-RAS International Conference on Humanoid Robots
  sub: RO
  rank: {ccf: N, core: N}
  dblp: humanoids
  confs:
    - year: 2099
      id: humanoids99
      link: https://humanoids.example
      timeline:
        - deadline: '2099-06-01 23:59:59'
      timezone: UTC+9
"""


def test_extra_file_adds_conferences_and_registration_dates(tmp_path, app):
    extra = tmp_path / "extra.yml"
    extra.write_text(EXTRA, encoding="utf-8")
    app.catalog = conferences.load_all(tmp_path / "conference", extra)
    assert [r["key"] for r in search(app, kind="conference", field="RO")] == ["humanoids"]
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    state = app.handle("POST", "/api/submitted", {"venue": "CVPR 2099", "on": True})
    kinds = {e["label"]: e["kind"] for e in state["events"]}
    assert kinds == {
        "Paper deadline": "submission",
        "Camera-ready deadline": "camera-ready",
        "Registration deadline": "registration",
    }, "the checked edition replaces the ccf-deadlines edition of the same year"
    assert state["conferences"][0]["ccf"] == "A", "ranks still come from ccf-deadlines"


def test_own_event_keeps_its_kind_and_rejects_an_unknown_one(app):
    state = app.handle("POST", "/api/event", {"name": "early-bird", "date": "2098-05-01", "kind": "registration"})
    assert state["events"][0]["kind"] == "registration"
    assert app.handle("POST", "/api/event", {"name": "note", "date": "2098-05-02"})["events"][1]["kind"] == "other"
    with pytest.raises(BadRequest, match="kind"):
        app.handle("POST", "/api/event", {"name": "x", "date": "2098-05-03", "kind": "party"})


def labels(state: dict) -> list[str]:
    return sorted(e["label"] for e in state["events"])


def test_marking_an_edition_submitted_flags_its_events(tmp_path, app):
    extra = tmp_path / "extra.yml"
    extra.write_text(EXTRA, encoding="utf-8")
    app.catalog = conferences.load_all(tmp_path / "conference", extra)
    state = app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    assert labels(state) == ["Camera-ready deadline", "Paper deadline", "Registration deadline"]
    assert not any(e["submitted"] for e in state["events"]) and state["submitted"] == []
    card = state["conferences"][0]
    assert (card["edition"], card["submitted"]) == ("CVPR 2099", False)
    assert [d["label"] for d in card["deadlines"]] == ["Paper deadline"], "the card counts down to submission dates only"

    state = app.handle("POST", "/api/submitted", {"venue": "CVPR 2099", "on": True})
    assert all(e["submitted"] for e in state["events"]) and state["submitted"] == ["CVPR 2099"]
    assert len(state["conferences"][0]["deadlines"]) == 3, "a submitted edition counts down to every date"

    state = app.handle("POST", "/api/submitted", {"venue": "CVPR 2099", "on": False})
    assert not any(e["submitted"] for e in state["events"])


def test_paper_deadline_is_hidden_once_its_required_abstract_deadline_has_passed(app):
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    # CVPR 2099: abstract 2098-11-10, paper 2098-12-01, both AoE.
    app.clock = lambda: datetime(2098, 11, 1, tzinfo=UTC)
    assert labels(app.handle("GET", "/api/state", {})) == ["Abstract deadline", "Paper deadline"]
    app.clock = lambda: datetime(2098, 11, 20, tzinfo=UTC)
    assert labels(app.handle("GET", "/api/state", {})) == ["Abstract deadline"], "no abstract sent, so the paper cannot be sent"
    state = app.handle("POST", "/api/submitted", {"venue": "CVPR 2099", "on": True})
    assert labels(state) == ["Abstract deadline", "Paper deadline"], "the abstract was sent, so the paper deadline matters again"


def test_conference_detail_lists_every_edition_and_date_including_tbd(app):
    detail = app.handle("GET", "/api/conference", {"key": "cvpr"})
    (edition,) = detail["editions"]
    assert (edition["venue"], edition["place"], edition["held"], edition["link"]) == ("CVPR 2099", "Seattle", "June 2099", "https://cvpr.example/2099")
    assert [(d["label"], d["kind"], d["when"]) for d in edition["dates"]] == [
        ("Abstract deadline", "submission", "2098-11-11T11:59:59Z"),
        ("Paper deadline", "submission", "2098-12-02T11:59:59Z"),
        ("Rebuttal deadline", "review", None),
    ]
    assert edition["dates"][2]["original"] == "TBD" and detail["watched"] is False
    with pytest.raises(BadRequest, match="목록에 없습니다"):
        app.handle("GET", "/api/conference", {"key": "nope"})


def test_journal_detail_links_to_its_homepage_or_falls_back_to_a_search(app):
    app.find_homepage = lambda issn: {"1552-3098": "https://ieeexplore.example/tro"}.get(issn, "")
    known = app.handle("GET", "/api/journal", {"issn": "1941-0468"})
    assert (known["name"], known["impact_factor"], known["link"]) == ("IEEE Transactions on Robotics", 11.1, "https://ieeexplore.example/tro")
    unknown = app.handle("GET", "/api/journal", {"issn": "2470-9476"})
    assert unknown["homepage"] == "" and unknown["link"].startswith("https://www.google.com/search?q=%22Science%20Robotics%22")
    with pytest.raises(BadRequest, match="데이터에 없습니다"):
        app.handle("GET", "/api/journal", {"issn": "0000-0000"})


def test_conference_card_links_to_its_latest_site(app):
    assert app.handle("GET", "/api/conference", {"key": "cvpr"})["link"] == "https://cvpr.example/2099"


class _Reply:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *_exc):
        return False

    def read(self, *_args) -> bytes:
        return self.body


def test_homepage_lookup_remembers_answers_and_refuses_odd_urls(tmp_path, monkeypatch):
    calls = []

    def answer(url, timeout, accept="*/*"):
        calls.append(url)
        url = "javascript:alert(1)" if "9999-9999" in url else "https://journal.example/"
        return _Reply(json.dumps({"homepage_url": url}).encode())

    monkeypatch.setattr(homepage.net, "urlopen", answer)
    cache = tmp_path / "homes.json"
    assert homepage.lookup("1552-3098", cache) == "https://journal.example/"
    assert homepage.lookup("1552-3098", cache) == "https://journal.example/" and len(calls) == 1, "the second ask is answered from the file"
    assert homepage.lookup("9999-9999", cache) == "", "only http and https links are passed to the page"

    def offline(url, timeout, accept="*/*"):
        raise urllib.error.URLError("no network")

    monkeypatch.setattr(homepage.net, "urlopen", offline)
    assert homepage.lookup("1111-1111", cache) == ""
    assert "1111-1111" not in json.loads(cache.read_text(encoding="utf-8")), "a failed lookup is retried next time"


TRACKED = """\
- title: ICRA
  description: Robotics and Automation
  sub: RO
  rank: {ccf: B, core: A*}
  dblp: icra
  confs:
    - year: 2099
      id: icra99
      link: https://icra.example
      timeline:
        - deadline: '2098-09-16 23:59:59'
          decision_deadline: '2099-01-31 23:59:59'
        - deadline: '2098-12-31 23:59:59'
          track: Journal paper transfer
          comment: accepted RA-L and T-RO papers only
      timezone: UTC-8
"""


def test_a_side_track_deadline_is_not_a_paper_submission(tmp_path, app):
    extra = tmp_path / "extra.yml"
    extra.write_text(TRACKED, encoding="utf-8")
    app.catalog = conferences.load_all(tmp_path / "conference", extra)
    app.clock = lambda: datetime(2098, 10, 1, tzinfo=UTC)
    state = app.handle("POST", "/api/watch", {"kind": "conference", "key": "icra"})
    kinds = {e["label"]: e["kind"] for e in state["events"]}
    assert kinds == {"Paper deadline": "submission", "Decision notification": "notification", "Journal paper transfer deadline": "track"}
    assert state["conferences"][0]["deadlines"] == [
        {"when": "2098-09-17T07:59:59Z", "label": "Paper deadline", "note": "", "venue": "ICRA 2099", "kind": "submission"},
    ], "the card does not count down to a transfer deadline as if a paper could still be sent"
    state = app.handle("POST", "/api/submitted", {"venue": "ICRA 2099", "on": True})
    assert [d["kind"] for d in state["conferences"][0]["deadlines"]] == ["submission", "notification"]


def test_first_run_without_internet_opens_with_the_hand_checked_conferences(tmp_path, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise urllib.error.URLError("no network")
    monkeypatch.setattr(conferences.net, "urlopen", refuse)
    built = cli.build_app(tmp_path)
    assert "학회 데이터를 받지 못했습니다" in built.startup_warnings[0]
    assert {"icra", "iros", "humanoids"} <= {c.key for c in built.catalog}
    assert built.handle("GET", "/api/state", {})["warnings"] == list(built.startup_warnings)


def test_widget_gets_the_dates_the_calendar_shows_by_default(app, tmp_path):
    app.widget_path = tmp_path / "widget.json"
    app.clock = lambda: datetime(2098, 11, 1, tzinfo=UTC)
    app.handle("POST", "/api/watch", {"kind": "conference", "key": "cvpr"})
    app.handle("POST", "/api/event", {"name": "SI on grasping", "date": "2098-12-20", "venue": "T-RO", "kind": "other"})
    widget = json.loads(app.widget_path.read_text(encoding="utf-8"))
    assert [(d["venue"], d["label"], d["kind"]) for d in widget["deadlines"]] == [
        ("CVPR 2099", "Abstract deadline", "submission"),
        ("CVPR 2099", "Paper deadline", "submission"),
        ("T-RO", "SI on grasping", "other"),
    ]
    app.handle("POST", "/api/unwatch", {"kind": "conference", "key": "cvpr"})
    widget = json.loads(app.widget_path.read_text(encoding="utf-8"))
    assert [d["label"] for d in widget["deadlines"]] == ["SI on grasping"], "the widget follows every change"
