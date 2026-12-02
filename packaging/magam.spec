# PyInstaller spec for Magam: a windowed app folder on Windows, Magam.app on macOS.
#
#     uv run --group build pyinstaller --noconfirm packaging/magam.spec
#
# The result goes to dist/Magam (Windows) or dist/Magam.app (macOS); the installers
# are made from it by packaging/windows/magam.iss and packaging/macos/build_app.sh.
import importlib.util
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT / "src"))
from magam import __version__  # noqa: E402

# The journal impact factors: only the data file of the impact-factor package, placed where
# magam.impact.default_db() looks first.
IF_DB = Path(next(iter(importlib.util.find_spec("impact_factor").submodule_search_locations))) / "data" / "impact_factor.sqlite3"

a = Analysis(
    [str(ROOT / "src" / "magam" / "__main__.py")],
    pathex=[str(ROOT / "src")],
    datas=[(str(ROOT / "src" / "magam" / name), "magam") for name in ("app.html", "extra_conferences.yml")]
    + [(str(IF_DB), "magam")]
    + collect_data_files("tzdata"),  # Windows has no time zone database of its own
    excludes=["tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Magam",
    console=False,
    icon=str(ROOT / "packaging" / "windows" / "magam.ico") if sys.platform == "win32" else None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Magam")

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Magam.app",
        icon=str(ROOT / "packaging" / "macos" / "AppIcon.icns"),
        bundle_identifier="io.github.oxeunn.magam",
        version=__version__,
        info_plist={
            "CFBundleDisplayName": "Magam",
            "CFBundleShortVersionString": __version__,
            "CFBundleVersion": __version__,
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "NSAppTransportSecurity": {"NSAllowsLocalNetworking": True},
        },
    )
