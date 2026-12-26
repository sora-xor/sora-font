# Sora 2.100 • Google Fonts review

This is a local review package for the [Sora family update](https://github.com/google/fonts/issues/5827). The two variable TrueType files include Latin and Cyrillic with a continuous weight range of 100–800. The default weight is 400. The regional extensions use the same slanted Cyrillic forms throughout.

The upstream release build uses the Glyphs files together with the extensions in `sources/`. Running fontmake directly on one Glyphs file omits the added drawings and the final naming and style linking. Run the following in the Sora repository to recreate the review inputs.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-googlefonts.txt
sources/build.sh --core --output .build/core --sources .build/core-masters
python sources/check.py --fonts .build/core
python sources/check_outlines.py --fonts .build/core
python sources/check_spacing.py --fonts .build/core
python sources/package.py --fonts .build/core --masters .build/core-masters
python sources/check_googlefonts.py --check-warnings
python sources/check_googlefonts.py --check-warnings --online --report dist/live.md
```

Open [the reading proof](Proof.html) offline to compare both styles, then print at A4 with browser headers and footers disabled. With the masters option, the archive includes two designspaces and six UFOs for inspection. The binaries are the outputs of the Sora build, including its metadata pass.

## Review notes

The online profile checks language shaping and published designer profiles. Preserve both designers’ credits. Coordinate a profile image for Jonathan Barnbrook with the designer and the Google Fonts team.

Review the added Latin and Cyrillic letters at text sizes. Test combining marks with m̃, į́, ĳ́, і́, ј́ and я́. Check that the ogonek stays attached and that the accent replaces the dot on each soft-dotted letter.

The `ofl/sora/article` folder contains the family article and its artwork. Use the article by itself. Keep the short project description in the upstream repository.

Soramitsu commissioned the original work from Barnbrook and released the typeface as open source. Both designers retain their credits. Sora uses the inherited `NONE` value until the distributor confirms a registered vendor ID. The build uses `VENDOR_ID` in `sources/metadata.py` for OS/2 and name ID 3, including Office faces. See the [vendor request](registration/Vendor.md) and [profile draft](registration/designer/README.md).

The local Google Fonts check writes `web-coverage.md` alongside its report. It compares both variable fonts with the declared Google Fonts subsets. The gaps include combining marks, Khmer riel, the Sora sign and encoded ligatures. The eight new currency signs are covered by the proposed subsets. Preserve the complete fonts and request upstream coverage for the missing characters.

## Proposed subset changes

The [subset review](subsets/README.md) includes reproducible patches for the Google Fonts maintainers and a [code point inventory](subsets/codepoints.tsv). Both proposals keep all 587 characters encoded in the review fonts. The first covers 11 more characters with no new overlap findings. The second covers 17 more shared characters and needs a policy decision about overlaps. U+E000 remains specific to Sora. These drafts have no effect on Google’s current service.

## Before submission

- Review the Ukrainian, Kazakh and Bashkir proofs with native readers. Check accent spacing, word rhythm, the Cyrillic diagonal joins, and the ExtraBold counters.
- Confirm the intended Latin and Cyrillic subsets with the Google Fonts team. Check delivery of combining marks, ₺, ₸, ₴, ₽ and the other currency signs with the web subsets. Test the variable fonts with their actual browser CSS.
- Record the final, published upstream commit in the source block of METADATA.pb. The draft deliberately leaves the commit unset. The repo's previous revision cannot reproduce these fonts.
- Update the existing Google Fonts discussion with the reviewed upstream version and request a fresh build. Use the two core variable files and review sources, leaving the alternative Office families and other script-specific builds out of the submission.
