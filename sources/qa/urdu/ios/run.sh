#!/bin/bash
# Run against a booted iOS Simulator. Pass its UDID and, optionally, a release folder.
set -euo pipefail
udid=${1:?Usage: run.sh SIMULATOR_UDID [output/Sora-Urdu]}
src=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$src/../../../.." && pwd)
release=${2:-"$root/output/Sora-Urdu"}
work="$root/.build/ur-platform/ios"
mkdir -p "$work"
run=$(mktemp -d "$work/test.XXXXXXXX")
app="$run/Probe.app"
id="org.sora.qa.urdu.ios-$(uuidgen)"
echo "$run"
echo "$id" > "$run/id"
if [[ ! -x "$work/Probe" || "$src/Probe.swift" -nt "$work/Probe" ]]; then
    xcrun --sdk iphonesimulator swiftc -sdk "$(xcrun --sdk iphonesimulator --show-sdk-path)" \
        -target "$(uname -m)-apple-ios17.0-simulator" -module-cache-path "$work/modules" \
        -parse-as-library "$src/Probe.swift" -o "$work/Probe"
fi
mkdir -p "$app/Release"
cp "$work/Probe" "$app"
cp -R "$release"/{variable,ttf,otf,woff2,Sora-Urdu.html,Sora-Urdu.css,OFL.txt} "$app/Release/"
cp "$src"/{Web.html,Web.js,Tester.js} "$app/Release/"
python3 - "$app" "$id" <<'PY'
import json
import plistlib
import sys
from pathlib import Path
app, identifier = Path(sys.argv[1]), sys.argv[2]
settings = dict(CFBundleIdentifier=identifier, CFBundleName="Urdu QA", CFBundleExecutable="Probe",
                CFBundleVersion="1", CFBundleShortVersionString="1.0", CFBundlePackageType="APPL",
                MinimumOSVersion="17.0", UILaunchScreen={}, UIDeviceFamily=[1,2],
                CFBundleSupportedPlatforms=["iPhoneSimulator"],
                UIApplicationSceneManifest={"UIApplicationSupportsMultipleScenes": False})
(app / "Info.plist").write_bytes(plistlib.dumps(settings))
files = sorted(f.name for f in (app / "Release/woff2").glob("*.woff2"))
assert len(files) == 18
script = app / "Release/Web.js"
script.write_text("const files = " + json.dumps(files) + ";\n" + script.read_text())
PY
codesign --force --sign - --timestamp=none "$app"
xcrun simctl install "$udid" "$app"
trap 'xcrun simctl uninstall "$udid" "$id" || true' EXIT
data=$(xcrun simctl get_app_container "$udid" "$id" data)
xcrun simctl launch "$udid" "$id"
for ((i=0; i<180; i++)); do
    [[ -f "$data/Documents/done" ]] && break
    sleep 1
done
cp -R "$data/Documents" "$run/results"
cat "$run/results/results.txt"
[[ -f "$run/results/done" && $(cat "$run/results/done") == 0 ]]
