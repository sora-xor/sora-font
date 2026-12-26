# Sora Burmese on Android 16

Use a **private, disposable Android 16 emulator** with an existing local adb server.
The probe requires a matching emulator serial, AVD directory and server port. It
works on the API 36 Google APIs image. Set `ANDROID_HOME` to the SDK and
`JAVA_HOME` to JDK 17. Install the repository Python dependencies, SDK platform
36, build tools 36.0.0 and platform tools.

Run from the repository root. Replace the three emulator arguments with your
own private emulator's values. Give each run a fresh output directory.

```sh
export PATH="$JAVA_HOME/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/build-tools/36.0.0:$PATH"
.venv/bin/python sources/qa/burmese/android/run.py \
  --emulator emulator-5632 --adb-port 5097 \
  --avd-dir "$ANDROID_AVD_HOME/SoraBurmeseIsolated.avd" \
  --compact output/Sora-Burmese --multilingual fonts \
  --output .build/burmese-android
```

Either edition can be omitted. Use `--variable-only` for a shorter test.
Each full edition covers 16 static TTFs, 16 static OTFs and both variable TTFs
at the eight named weights plus 375 and 625.

The runner compiles a temporary DEX archive and uses `app_process` in an isolated
emulator scratch directory. It removes that directory on exit. No app, system
font or setting is installed. When the command-line VM needs an initial Typeface
map, Android 16's test hooks supply a process-local Latin fallback without
Burmese coverage. This exercises the Android framework text stack in a shell
process. Application widgets, other OS builds and physical screens need
separate testing.

* `android.png` shows Android Canvas and StaticLayout output.
* `inputs.tsv` lists SHA-256 digests, short names and source files.
* `native.tsv` records the build fingerprint, baseline distances, ink margins
  and TextRunShaper glyphs, advances and positions. Every selected font buffer
  must match its input by CRC32. A missing glyph or fallback fails the run.
* `summary.txt` compares 79 strings per setting with HarfBuzz. Glyph sequences
  must match exactly. Positions and total advance allow 2 px at 1,000 px/em.
  Targeted outline checks use Android positions, including the dot below NA
  in စက္ကန့်၂ and အမိန့်ညွှန်ကြားချက်. The repeated ကြယ်ရောင် check uses the
  measured baseline distance.

At 11 sizes from 12 through 100 px/em the runner measures ရှူး သင်္ကြန် ရွှံ့ စက္ကန့်
on an offscreen bitmap with space around an unpadded StaticLayout. Negative
horizontal margins indicate overhang. A tightly cropped label can cut off the
first italic stroke or the last dot below. Allow 0.125 em plus one pixel on
each side, rounded up. Vertical overflow or ink beyond this horizontal padding
fails the check.
