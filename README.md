<p align="center">
  <img src="docs/icon.png" alt="" width="128" height="128">
</p>

<h1 align="center">Magam</h1>

<p align="center">
  <b>Every conference deadline you care about, and your own, on one month calendar.</b><br>
  Find conferences and journals by field, with CCF and CORE ranks, impact factors, and JCR quartiles. A desktop app for macOS and Windows.
</p>

<p align="center">
  <a href="https://github.com/oxeunn/magam/releases/latest/download/Magam.dmg"><img alt="Download for macOS" src="https://img.shields.io/badge/Download-macOS-2EA44F?style=for-the-badge&logo=apple&logoColor=white"></a>
  <a href="https://github.com/oxeunn/magam/releases/latest/download/Magam-Setup.exe"><img alt="Download for Windows" src="https://img.shields.io/badge/Download-Windows-0078D4?style=for-the-badge&logo=windows&logoColor=white"></a>
</p>

<p align="center">
  <a href="https://github.com/oxeunn/magam/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/oxeunn/magam?label=release"></a>
  <a href="https://github.com/oxeunn/magam/actions/workflows/build.yml"><img alt="Build" src="https://github.com/oxeunn/magam/actions/workflows/build.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="Magam showing December with an RSS paper deadline, a T-RO special issue, and the user's own events, next to a list of upcoming deadlines with D-day counts">
</p>

*Magam* (마감) is Korean for "deadline". It is for the moment you plan the next submission: which deadlines are coming, how many days are left, and which venue is worth aiming for.

The interface is in Korean, and every time is shown in Korea Standard Time (KST), converted from the AoE or local time the conference publishes.

## Features

- **One calendar for every deadline.** Add the conferences you follow, and their abstract and paper deadlines land on a month calendar, color-coded by kind, with a D-day count for each.
- **Your own dates, too.** Add a special-issue deadline, a draft due to your advisor, or an early-registration date to any day.
- **Follows a paper after you submit.** Mark an edition as submitted, and its rebuttal, notification, camera-ready, and registration dates appear. Paper deadlines you can no longer meet drop off.
- **Find venues by field.** Browse about 410 conferences by field, with CCF and CORE ranks, and about 22,000 journals with their impact factor and JCR quartile. Search by name or ISSN.
- **Every date of an edition, with its source.** Click a conference to see each edition's dates (TBD when unannounced), its location, and where the dates came from.
- **Desktop widgets (macOS).** A list of the next deadlines with D-days, and a month calendar. They turn over at midnight on their own, without the app open.
- **Updates itself.** When a newer release is out, Magam downloads it in the background, checks it against the release's checksum, and offers to restart. If you keep working, it installs when you quit.

<p align="center">
  <img src="docs/widget-calendar.png" alt="The month calendar widget: December with a colored dot under each deadline, and the next three deadlines beside it" width="364">
  &nbsp;
  <img src="docs/widget-list.png" alt="The deadline list widget: RSS 2027 in 2 days, a draft in 7, a T-RO special issue in 12" width="170">
</p>

## Install

Download from the [latest release](https://github.com/oxeunn/magam/releases/latest). The app carries everything it needs, so there is nothing else to install.

### macOS

1. Open `Magam.dmg` and drag **Magam** into **Applications**.
2. The first time you open it, macOS may say it cannot verify the developer. Open **System Settings → Privacy & Security**, scroll down, and click **Open Anyway**. Magam is signed ad hoc but not notarized by Apple, so macOS asks once.

Requires an Apple silicon Mac (M1 or later) running macOS 11 or later. The widgets need macOS 14 or later.

### Windows

1. Run `Magam-Setup.exe`. It installs for your account only, with no administrator rights, and adds **Magam** to the Start menu.
2. If Windows SmartScreen says it protected your PC, click **More info → Run anyway**. The installer is not code-signed, so Windows warns once.

Requires 64-bit Windows 10 or 11. The window is drawn by Microsoft Edge WebView2, which comes with Windows.

### Updates

After the first install there is nothing to download by hand. Magam asks GitHub for the latest release when it starts and every 12 hours; click **업데이트 확인** ("check for updates") next to the version at the top to ask now. A downloaded update shows **재시작해서 업데이트** ("restart to update").

### Verify the download

Each file in a release has a matching `.sha256`.

```sh
shasum -a 256 Magam.dmg                       # macOS
certutil -hashfile Magam-Setup.exe SHA256      # Windows
```

## Using Magam

The right-hand panel has three tabs: **일정** (schedule) for the selected day and what is coming up, **찾기** (find) for conferences and journals, and **내 목록** (my list) for what you follow.

| To | Do this |
| --- | --- |
| Change month | `‹` **오늘** `›` above the calendar, or the keys `←` `→` `T` (today) |
| See a day | Click it. Its dates appear under **일정** |
| Add your own date | Click a day, then **+ 이 날에 일정 추가** ("add an event on this day"), or press `N`. A venue (such as T-RO) and a time are optional |
| Follow a conference | **찾기** → 학회 (conferences) → pick a field or search → **+ 캘린더에 추가** ("add to calendar") |
| Follow a journal | **찾기** → 저널 (journals) → pick a field, or search by name or ISSN → **+ 내 목록에 추가** ("add to my list") |
| See a conference's editions | Click its name. Each edition lists every date, its location, and the source of the dates; click a date to jump there |
| See a journal | Click its name for the impact factor, quartile, ISSN, and the events you linked to it |
| Open a website | Click `↗` next to a name. Journal sites are looked up on OpenAlex by ISSN; if none is found, a search opens |
| Mark a paper submitted | Click **+ 2027 제출함** ("submitted to 2027") next to a conference or its deadline |
| Unfollow | Click **✓ 추가됨** ("added") again, or remove it under **내 목록** |
| Jump to search | `/`. `Esc` closes a detail view or a form |

### Colors

Click a kind in the legend above the calendar to show or hide it. When Magam opens, only paper submissions are shown; your own events and every date of an edition you marked submitted are always shown.

| Kind | Color | What it is |
| --- | --- | --- |
| Paper submission | red | Abstract and paper deadlines |
| Registration | blue | Author and early registration |
| Camera-ready | amber | Final version |
| Rebuttal, Notification | grey | Rebuttal deadline and decision |
| Other tracks | teal | Deadlines outside the main paper track: journal-paper transfer, late-breaking results, session proposals |
| Other | green | Anything else of your own |

Rank badges use one purple, darker for higher ranks (CCF A, CORE A\*, and JCR Q1 are darkest); an unranked venue has a dotted outline. `JIF` is the Journal Impact Factor.

When a conference has a separate abstract deadline, its paper deadline is hidden once the abstract deadline passes. If you sent an abstract, mark the edition submitted to bring it back.

Journals take papers year-round, so they have no deadlines of their own. Add a special issue's deadline as your own event.

### Widgets

On macOS, right-click the desktop, choose **Edit Widgets…**, and search for `Magam`.

| Widget | Sizes | Shows |
| --- | --- | --- |
| 다가오는 마감 (upcoming deadlines) | small, medium, large | The next deadlines with their D-day |
| 마감 캘린더 (deadline calendar) | medium, large | This month with each deadline marked; the medium size lists the next three beside it |

The widgets show the dates the calendar shows when it opens: paper submissions, every date of an edition you marked submitted, and your own events. Magam updates them when it opens and whenever you change your list.

## Where your data lives

Everything you follow and add is in one file, `watchlist.yaml`. Updating or uninstalling Magam keeps it.

| What | Where |
| --- | --- |
| Your list and events | macOS: `~/Library/Application Support/Magam/watchlist.yaml`<br>Windows: `%APPDATA%\Magam\watchlist.yaml` |
| What the widgets show | `widget.json` in the same folder |
| Downloaded conference data | `cache/` in the same folder |
| Logs | `logs/magam.log` in the same folder |

You can edit `watchlist.yaml` by hand; a name Magam does not recognize shows as a warning at the top of the window. Magam rewrites the file when you change your list in the app, so comments you add are not kept.

## Where the data comes from

| Data | Source | Limits |
| --- | --- | --- |
| Conference deadlines, fields, CCF and CORE ranks | [ccfddl/ccf-deadlines](https://github.com/ccfddl/ccf-deadlines) (MIT), downloaded each time Magam opens | About 385 computer science conferences. No registration or camera-ready dates |
| 27 robotics and control conferences | [`extra_conferences.yml`](src/magam/extra_conferences.yml), checked by hand against each official page; every entry records its `source` and the day it was `checked` | Changes only with a Magam release. Dates whose page names no time zone are entered as AoE; the Korean conferences (KRoC, ICROS) in KST |
| Journal impact factors and JCR quartiles | The SQLite file in the PyPI package [`impact-factor`](https://pypi.org/project/impact-factor/) 1.1.4 (MIT) | An unofficial redistribution of JCR with no stated source. Use it to compare; check numbers for a paper or an application against JCR itself |
| Journal fields | Words in the journal's title (robotics = words starting with robot, mechatron, humanoid, autonomous) | Broad journals such as Nature fall under no field; search for them by name |
| Journal websites | [OpenAlex](https://openalex.org), sent only the ISSN | When none is found, a search opens instead |

Without internet, Magam opens with the conference data it downloaded last and says so at the top. On a first start without internet, only the 27 hand-checked conferences appear.

## Security

- The window talks to a local web server on `127.0.0.1` with a random port. Other machines on your network cannot reach it.
- Every API call needs a token made fresh each time the app starts, so other pages open in your browser cannot read or change your list.
- To notice new versions, Magam asks GitHub for the latest release. The request carries nothing but the app's version. Updates come only from this repository's releases and must match the published SHA-256 checksum before they install.

## Build from source

You need [uv](https://docs.astral.sh/uv/).

```sh
uv run magam                    # open the app window
uv run magam --no-window        # serve on a free port and print the URL
uv run --group dev pytest       # tests
packaging/macos/widget/render.sh OUT [widget.json]   # draw the widgets to PNGs in OUT
```

`MAGAM_HOME` sets the data folder, for trying things without touching your own list.

To build the installers:

| Platform | Command | Output |
| --- | --- | --- |
| macOS (needs Xcode) | `packaging/macos/build_app.sh` | `dist/Magam.dmg` |
| Windows | `uv run --group build pyinstaller --noconfirm packaging/magam.spec`<br>then `iscc /DAppVersion=1.0.0 packaging\windows\magam.iss` with [Inno Setup](https://jrsoftware.org/isinfo.php) | `dist\Magam-Setup.exe` |

### Releasing

GitHub Actions tests every push and builds both installers. To publish a release, set `__version__` in `src/magam/__init__.py`, then push a matching tag:

```sh
git tag v1.2.0 && git push origin v1.2.0
```

The workflow builds and smoke-tests the DMG and the Windows installer, installs the latter silently and starts it, then attaches both, with their checksums, to a new release.

### Project layout

```
src/magam/
  cli.py                 entry point: data folder, window, logging, --check
  model.py               core types and time-zone rules
  app.py                 the calendar's state and actions, and widget.json
  server.py              the local web server
  conferences.py         ccf-deadlines download and parsing
  extra_conferences.yml  the hand-checked conferences
  impact.py              journal impact factors
  homepage.py            journal websites from OpenAlex
  watchlist.py           watchlist.yaml
  update.py              self-update
  app.html               the page
packaging/
  magam.spec             PyInstaller
  macos/                 build_app.sh (widget, sign, DMG), dmg_settings.py, icons
  macos/widget/          the widgets (SwiftUI) and render.sh
  windows/               magam.iss (Inno Setup installer), icon
  make_icon.py           draws every icon
tests/
.github/workflows/build.yml
```

## License

[MIT](LICENSE)
