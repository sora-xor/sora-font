#!/usr/bin/env bash
# Usage: bash run.sh FONTS NEW_OUTPUT_DIRECTORY EMULATOR_SERIAL
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
fonts=${1:?Provide a root containing variable, ttf and otf}
output=${2:?Provide a new output directory}
serial=${3:?Specify the Android 16 emulator serial}
sdk=${ANDROID_HOME:?Set ANDROID_HOME}
jar="$sdk/platforms/android-36/android.jar"
d8="$sdk/build-tools/${BUILD_TOOLS_VERSION:-36.0.0}/d8"
transport() { "$sdk/platform-tools/adb" -s "$serial" "$@"; }
if [[ $(transport shell getprop ro.kernel.qemu | tr -d '\r') != 1 ||
      $(transport shell getprop ro.build.version.sdk | tr -d '\r') != 36 ]]; then
    echo "Expected an Android 16 emulator." >&2
    exit 1
fi
mkdir -p "$(dirname "$output")"
mkdir "$output"
mkdir "$output/classes"
javac -encoding UTF-8 --release 11 -cp "$jar" -d "$output/classes" "$here/ArabicProbe.java"
"$d8" --min-api 34 --lib "$jar" --output "$output/probe.jar" "$output"/classes/org/sora/qa/arabic/*.class
python "$here/prepare.py" "$fonts" "$output" full
cd "$output"
guest=$(transport shell mktemp -d /data/local/tmp/sora-arabic-qa.XXXXXXXX | tr -d '\r')
[[ "$guest" =~ ^/data/local/tmp/sora-arabic-qa\.[0-9a-zA-Z]{8}$ ]]
trap 'transport shell "rm -rf $guest"' EXIT
transport push payload/. "$guest/"
lang=$(cat mode)
transport shell "cd $guest && chmod 444 probe.jar && CLASSPATH=$guest/probe.jar app_process /system/bin org.sora.qa.arabic.ArabicProbe Sora $lang" > native.tsv
transport pull "$guest/android.png" android.png
python "$here/verify.py" . | tee check.txt
