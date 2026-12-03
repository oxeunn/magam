#!/bin/zsh
# Build dist/Magam.app and dist/Magam.dmg (plus its .sha256) on macOS.
#
#     packaging/macos/build_app.sh
#
# Needs uv and Xcode (for the widgets).
set -euo pipefail
here="${0:A:h}"
root="${here:h:h}"
cd "$root"
version=$(python3 -c 'import sys; sys.path.insert(0, "src"); from magam import __version__; print(__version__)')
app=dist/Magam.app

uv run --group build pyinstaller --noconfirm --clean --distpath dist --workpath build packaging/magam.spec

# Adds the widgets and signs everything ad hoc (no Apple Developer ID): a valid signature, so
# macOS offers "Open Anyway" instead of "damaged".
"$here/widget/build_widget.sh" "$app" "$version"
"$app/Contents/MacOS/Magam" --check

rm -f dist/Magam.dmg
uv run --group build dmgbuild -s "$here/dmg_settings.py" -D app="$app" -D icon="$here/AppIcon.icns" Magam dist/Magam.dmg
(cd dist && shasum -a 256 Magam.dmg > Magam.dmg.sha256)
echo "Built dist/Magam.dmg (Magam $version)"
