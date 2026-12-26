# Native Android checks for Sora Urdu

The test application bundles the desktop TTF, OTF and variable fonts from `output/Sora-Urdu`. It has no network permissions. Each `TextView` receives only the font, text, color, size and Urdu locale. The first pass keeps Android's defaults. The second disables `includeFontPadding`. Both passes leave the text untouched and use the platform's line height and padding.

Use an unlocked dedicated emulator running Android 8.0 (API 26) or later. The example uses SDK 36, build tools 36.0.0, JDK 17 and the repository Python environment. Set `ANDROID_HOME`, `JAVA_HOME` and `ANDROID_SERIAL` for your emulator and run from the repository root.

```sh
source .venv/bin/activate
dir=.build/ur-native/qa
src=sources/qa/urdu/android
export PATH="$ANDROID_HOME/platform-tools:$PATH"
export URDU_QA_DIR="$PWD/$dir/app"
bash "$src/build.sh"
api=$(adb shell getprop ro.build.version.sdk | tr -d '\r')
results=$(mktemp -d "$dir/api-$api.XXXXXX") &&
echo "$results" &&
adb shell getprop ro.build.fingerprint > "$results/image.txt" &&
adb install --no-incremental --no-streaming -r -t "$URDU_QA_DIR/qa.apk" &&
adb shell am instrument -w org.sora.qa.urdu/.Check | tee "$results/instrument.log" &&
if grep -q '^INSTRUMENTATION_RESULT: result=complete' "$results/instrument.log" &&
   grep -q '^INSTRUMENTATION_CODE: -1' "$results/instrument.log"; then
    adb shell -T run-as org.sora.qa.urdu cat files/specimen.png > "$results/specimen.png" &&
    adb shell -T run-as org.sora.qa.urdu cat files/report.tsv > "$results/report.tsv" &&
    python "$src/verify.py" --report "$results/report.tsv" &&
    adb uninstall org.sora.qa.urdu
else
    echo "Incomplete Android run. See $results/instrument.log" >&2
    false
fi
```

The app compares Android's rendered view pixel by pixel with its own layout drawn on a larger, unclipped bitmap. It tests ordinary text, vowels and stacked marks at 100 px across 52 face settings. Eight representative settings also cover standalone words, multiline text at 16, 24 and 40 px, and `StaticLayout` ink margins at 100 px. Negative margins indicate ink outside the nominal text box.

The verifier compares 2,132 shaped runs at 1,000 px with HarfBuzz. On Android 8–11, the app measures right-to-left run widths with `Paint.getRunAdvance`. These measurements can reveal changes in spacing or shaping. They cannot confirm individual glyph IDs or rule out fallback. On Android 12 and later, the app uses `TextRunShaper` to check glyph IDs, advances and offsets. It also checks the source buffer of every glyph against the selected font to detect fallback.

All versions run the same 1,696 pixel comparisons and 64 layout scans with the desktop fonts. The native specimen in `specimen.png` is drawn by the same view available in the app's `.Specimen` activity. To compare releases, select each emulator with `ANDROID_SERIAL` and repeat from the `api=` line using the same APK.

### Test only the variable pair on Android 8 through 16

Add `--variable-only` to both the build and verification commands. Use the same APK on API 26 through 36, including API 32 for Android 12L. The only font assets are the upright and italic TTFs loaded by `Typeface.Builder`. Check the APK with `unzip -Z1 "$URDU_QA_DIR/qa.apk" | grep -E '\.(ttf|otf)$'`.

Each style runs at 100, 200, 300, 375, 400, 500, 600, 625, 700 and 800. Every weight gets the full suite at 16, 24, 40 and 100 px with default and disabled padding. Expect 3,360 pixel comparisons, 160 layout scans and 820 shaping runs. In particular, check **پٍ** at Thin and ExtraLight, the joins in **مسلسل** and the spaces in **ٹھنڈی ہوا چل رہی ہے۔** at 625. The app also draws the reading specimen using only these variable files.

The verifier checks the language, feature and text of every shaping run in order for each weight. It rejects missing or duplicated samples and non-finite positions. API 26–29 round each glyph advance at 1,000 px. API 30 retains fractional advances. From API 31 the test also compares the source font, glyph IDs and positions of all 6,120 glyphs.

For Android 16, run the same APK on the `default` and `google_apis` system images. Both report API 36. Keep the two results directories and check `image.txt` in each. On the Google APIs emulator, confirm that `adb shell cmd package path com.google.android.gms` returns a package path. If instrumentation stops during startup, wait for the emulator to finish booting and repeat the run. Only compare complete reports. Use `diff -u` on the two `report.tsv` files to locate any changes in the measured values.

To reproduce the [Android 8 comparison](../../../../documentation/urdu-platforms/android8-variable.png), add `--before PATH` pointing to the previous release’s variable directory when building. Omit that option for the two-file isolation test.

### Test the optional static XML family

Pass `--fonts output/Sora-Urdu-Android` to both `build.sh` and `verify.py` in the example above. Use a separate results directory for this run. The build compiles the package’s actual XML and TTF resources with AAPT2. The app requests all 16 files through Android’s resource loader and checks normal, bold, italic and bold italic through the family. Each of the 20 settings runs at 16, 24, 40 and 100 px. Expect 3,360 pixel comparisons, 160 layout scans and 820 shaping samples.

For pixel comparisons alone, run the following commands after installation. When testing Android resources, add `--fonts output/Sora-Urdu-Android` to the verifier command.

```sh
adb shell am instrument -w -e viewsOnly true org.sora.qa.urdu/.Check
adb shell -T run-as org.sora.qa.urdu cat files/report.tsv > "$results/views.tsv"
python "$src/verify.py" --views "$results/views.tsv"
```

To test a staged build, pass `--fonts PATH` to both the build script and verifier. Use a directory containing `variable`, `ttf` and `otf` for the desktop fonts or `res/font` for the Android package. Add `--before PATH` to the build command to include an earlier pair of variable fonts. The app will render an additional side-by-side image of Android's default text views at matching baselines. Retrieve it with `adb shell -T run-as org.sora.qa.urdu cat files/comparison.png > "$results/comparison.png"` after the test.
