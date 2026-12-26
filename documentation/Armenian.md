# Armenian in Sora · Հայերեն

[![Armenian and English samples in Sora](../docs/sora-armenian.png)](../docs/index.html?lang=hy)

## Use the fonts

Choose **Sora** in your application for Armenian and English. Install the two [variable TTFs](../fonts/variable/) for upright and italic styles at weights from 100 to 800. For applications that require individual styles, choose the [static TTFs](../fonts/ttf/) or [OTFs](../fonts/otf/). Try your own text in the [Armenian specimen](../docs/index.html?lang=hy).

For the web, use one [multilingual package](Building.md#multilingual-release) and keep its directory structure. Mark Armenian passages with `lang="hy"`.

- For the full or variable package, copy `sora.css`, both variable files under `fonts/woff2/` and `OFL.txt`.
- For `Sora-Multilingual-Web.zip`, copy `sora.css`, the entire `fonts/` directory and `OFL.txt`. The browser loads the Armenian files on demand. Latin text and shared punctuation can also load the Latin and Cyrillic files.

```html
<link rel="stylesheet" href="sora.css">
<style>
  body { font-family: "Sora", sans-serif; }
  .amount { font-variant-numeric: tabular-nums; }
</style>
<p lang="hy">Կապույտ երկինք <span lang="en">· Blue sky</span></p>
<p lang="hy">Գինը՝ <span class="amount">12 500 ֏</span></p>
```

### Smaller downloads

The nine-script package `Sora-Multilingual-Compact.zip` keeps the **Sora** family name, line spacing and all 99 Armenian characters. It includes Latin, Cyrillic, Armenian, Georgian, Hebrew, Arabic, Thaana, Ethiopic and Khmer. Use either this package or the full desktop family on one machine. Their font menu names are identical.

The [three-script edition](../output/Sora-Armenian/) includes Armenian, Latin and Cyrillic. It has its own family name, **Sora Armenian**, [stylesheet](../output/Sora-Armenian/sora-armenian.css) and [offline tester](../output/Sora-Armenian/Sora-Armenian.html).

## Letterforms and spacing

The round shapes of **Օօ** use the same drawings as **Oo**. The two cups of **ա** reverse the shoulders of **m**. The hook of **մ**, angled tail of **Ա** and low bar of **ք** have flat cuts that echo Sora's Latin terminals. Compare **Երևան** and **Yerevan** at the same size to see how the two alphabets share a baseline, x-height and italic angle.

The family covers 99 Armenian characters. These include the letters, punctuation, modifiers, both eternity signs, the dram and the five presentation ligatures. The repertoire follows the Unicode charts for [Armenian](https://www.unicode.org/charts/PDF/U0530.pdf) and [Alphabetic Presentation Forms](https://www.unicode.org/charts/PDF/UFB00.pdf).

- Type Armenian punctuation in its normal position, as in **Որտե՞ղ ես։** Kerning brings the question mark close to the vowel.
- Keep kerning enabled for **է՞**, **մի՛ գնա** and **մե՞կ**. The raised signs ՛ ՜ ՞ ՟ also follow the final vowel when ﬕ or ﬔ is typed directly or formed by the discretionary ligature feature.
- Use **tnum** to give ֏ the same 676-unit advance as the tabular digits.
- The pairs մն, մե, մի, վն and մխ stay separate by default. Enable discretionary ligatures (`font-variant-ligatures: discretionary-ligatures`) to see ﬓ, ﬔ, ﬕ, ﬖ and ﬗ. The single character **և** is available in either setting.

## Build and verify

The [default build](Building.md#multilingual-release) includes Armenian. From the project root, run the following checks on the main Sora fonts. The second command compares the drawings, advances and positioning with the three-script edition at every integer weight from 100 to 800.

```sh
python sources/check_armenian.py --fonts fonts
python sources/check_armenian.py --fonts fonts --reference output/Sora-Armenian --all-weights
```

### Nine-script Sora

The complete 19-script family exceeds FontBakery’s 1 MiB recommendation. Its static TrueTypes also use nine Devanagari and Thai drawings whose contours differ from the reference set. The smaller package keeps the same nine scripts in every format. The packager subsets the full Sora binaries, recalculates metrics and checks shaping against the originals. Run stock Universal separately for each desktop format with warnings treated as errors.

```sh
python sources/package_multilingual_compact.py --fonts fonts
unzip -oq dist/Sora-Multilingual-Compact.zip -d .build/compact
compact=.build/compact/fonts
python sources/check_armenian.py --fonts "$compact" --reference fonts --all-weights
for format in variable ttf otf; do
  fontbakery check-universal --skip-network --full-lists --error-code-on WARN "$compact/$format/"*
done
```

### Sora Armenian

To rebuild the three-script edition, run the following commands.

```sh
sources/build.sh --armenian --output .build/hy/compact
python sources/check.py --fonts .build/hy/compact --armenian
python sources/check_armenian.py --fonts .build/hy/compact
python sources/package_armenian.py
(cd output/Sora-Armenian && shasum -a 256 -c SHA256SUMS)
```

The last two steps create and verify the files under `output/Sora-Armenian/`. The packager also writes `dist/Sora-Armenian.zip`.

The default multilingual build and the compact edition both use [armenian.py](../sources/extensions/armenian.py) for letters and spacing and [armenian_signs.py](../sources/extensions/armenian_signs.py) for signs. The [script checks](../sources/check_armenian.py) shape words, test letter pairs for collisions, compare stems and bowls with Latin and inspect intermediate variable weights.
