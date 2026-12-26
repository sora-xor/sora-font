#!/usr/bin/env bash
# Run from the repository root with the Android 36 SDK, JDK 17 and the
# project's Python environment. The generated key signs only this test APK.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
dest="${URDU_QA_DIR:-$PWD/.build/ur-native/qa/app}"
jar="${ANDROID_HOME:?}/platforms/android-36/android.jar"
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/build-tools/36.0.0:$PATH"
mkdir -p "$dest"
stage=$(mktemp -d "$dest/build.XXXXXX")
trap 'rm -rf "$stage"' EXIT
mkdir "$stage/classes" "$stage/assets"
python3 "$src/verify.py" --prepare "$stage/assets" "$@"
cd "$stage"
javac -encoding UTF-8 --release 11 -cp "$jar" -d classes "$src"/{Check,Specimen}.java
d8 --min-api 26 --lib "$jar" --output . classes/org/sora/qa/urdu/*.class
set --
if [[ -d res/font ]]; then
    aapt2 compile --dir res -o resources.zip
    set -- resources.zip
fi
aapt2 link -I "$jar" --manifest "$src/AndroidManifest.xml" -A assets -0 ttf -0 otf -o base.apk "$@"
zip -q base.apk classes.dex
zipalign -f 4 base.apk aligned.apk
cd "$dest"
if [[ ! -e qa.jks ]]; then
  keytool -genkeypair -keystore qa.jks -alias qa -keyalg RSA -dname CN=UrduQA -validity 3650 -storepass android -keypass android
fi
apksigner sign --ks qa.jks --ks-pass pass:android --out qa.apk "$stage/aligned.apk"
