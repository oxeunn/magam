#!/bin/zsh
# Compile the widget and put it into an existing Magam.app, then sign both.
#
#     packaging/macos/widget/build_widget.sh dist/Magam.app 1.1.0
#
# Needs Xcode (not just the Command Line Tools) for the WidgetKit SDK.
set -euo pipefail
here="${0:A:h}"
app="${1:A}"
version="$2"
if [[ "$(xcode-select -p)" == */CommandLineTools ]]; then
  export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
fi
appex="$app/Contents/PlugIns/MagamWidget.appex"
rm -rf "$appex"
mkdir -p "$appex/Contents/MacOS"
sed "s/__VERSION__/$version/g" "$here/Info.plist" > "$appex/Contents/Info.plist"
# Like Xcode, start the widget in the system's extension entry point, not in Swift's main.
xcrun swiftc -target arm64-apple-macos14.0 -sdk "$(xcrun --sdk macosx --show-sdk-path)" -O \
  -parse-as-library -application-extension -module-name MagamWidget \
  -Xlinker -e -Xlinker _NSExtensionMain \
  "$here/MagamWidget.swift" -o "$appex/Contents/MacOS/MagamWidget"

# Ad-hoc signatures, inside out: the widget keeps its own sandbox entitlements, so the app is
# signed without --deep (which would re-sign the widget without them).
codesign --force --deep --sign - "$app"
codesign --force --sign - --entitlements "$here/MagamWidget.entitlements" --options runtime "$appex"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
echo "added the widget to $app"
