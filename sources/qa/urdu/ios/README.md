# Sora Urdu on iOS

Use Xcode with a booted iPhone simulator and Python 3. From the repository root, find its UDID and run the probe against the unpacked release.

```sh
xcrun simctl list devices booted
sources/qa/urdu/ios/run.sh "$UDID" output/Sora-Urdu
```

The runner builds a temporary app, copies the results to a unique directory under `.build/ur-platform/ios` and uninstalls the app on exit. It leaves the simulator running. The test loads only local resources.

- Core Text checks 21 strings in each static desktop font and at weights 100, 400, 625 and 800 in both variable TTFs. It checks for fallback, missing glyphs and the different Urdu and Arabic joins.
- UIKit draws the native reading proof. WKWebView loads all 18 WOFF2 files, checks the width of the joined forms and exercises the packaged tester.
- The tester compares the vertical length of visible ink against Core Text at the same size. This catches marks clipped inside an input even when its outer bounds look correct. Inspect `Tall.png`, `Low.png`, `Stack.png` and `Cascade.png` alongside `results.txt`.
