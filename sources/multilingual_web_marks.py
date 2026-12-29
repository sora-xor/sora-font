"""Use the same Sora webfont for each dotted circle, mark and joining sequence."""

# These are language tags, including script-specific subtags for Mongolian.
MARK_FAMILIES = {
    'latin-cyrillic': 'en fr pl ga ro mo tr az crh tt uk ru kk ba sr bg be mn-Cyrl',
    'armenian': 'hy',
    'hebrew': 'he yi',
    'arabic-thaana': 'ar ur dv fa',
    'indic': 'hi mr ne sa bn as',
    'thai': 'th',
    'tibetan': 'bo dz',
    'myanmar': 'my',
    'khmer': 'km',
    'mongolian': 'mn-Mong mnc',
    'ethiopic': 'am ti',
}
EXPANDED_MARK_FAMILIES = {
    **MARK_FAMILIES,
    'latin-cyrillic': MARK_FAMILIES['latin-cyrillic'] + ' vi yo ig ha',
    'arabic-thaana': MARK_FAMILIES['arabic-thaana'] + ' ckb ug ps sd',
    'greek': 'el grc',
    'gurmukhi': 'pa',
    'gujarati': 'gu',
    'odia': 'or',
    'tamil': 'ta',
    'telugu': 'te',
    'kannada': 'kn',
    'malayalam': 'ml',
    'sinhala': 'si',
    'lao': 'lo',
}


def _faces(name, family):
    rules = []
    for style in ('normal', 'italic'):
        rules.append(f'''@font-face {{
  font-family: "{family}";
  src: url("fonts/Sora-{name}-{style}.woff2") format("woff2");
  font-style: {style};
  font-weight: 100 800;
  font-display: swap;
}}''')
    return rules


def language_stylesheet(groups, families=MARK_FAMILIES):
    """Keep shared punctuation and the surrounding text in one shaping run.

    Ordinary unicode-range rules cannot assign a slash to Tibetan in one
    sentence and to Latin in the next. Reuse the existing files for explicit
    language spans. Zero specificity lets a page select another face.
    """
    rules = []
    for name in groups:
        family = f"Sora Mark {name}"
        rules.extend(_faces(name, family))
        selectors = ", ".join(f"[lang]:lang({tag})" for tag in families[name].split())
        rules.append(f':where({selectors}) {{ font-family: "{family}", "Sora", sans-serif; }}')
    return ("\n/* Language-specific punctuation */\n" + "\n\n".join(rules) + "\n").encode()


def mark_stylesheet(families=MARK_FAMILIES):
    rules = ['''/* Optional companion to sora.css. Use <span class="sora-mark" lang="he">◌ַ</span>
   to demonstrate a combining mark, or <span class="sora-run" lang="hi">(हूँ)</span>
   for script-specific punctuation spacing. Both classes also accept inherited
   language tags. Each rule reuses the original webfont URL. */''']
    for name, languages in families.items():
        family = f"Sora Mark {name}"
        rules.extend(_faces(name, family))
        selectors = ',\n'.join(f'.{cls}:lang({lang})'
                                 for cls in ('sora-mark', 'sora-run') for lang in languages.split())
        rules.append(selectors + ' {\n  font-family: "' + family + '", "Sora", sans-serif;\n}')
    return ('\n\n'.join(rules) + '\n').encode()


def add_mark_styles(contents, families=MARK_FAMILIES):
    """Add opt-in, language-scoped CSS without any new font downloads."""
    for name in families:
        for style in ("normal", "italic"):
            path = f"fonts/Sora-{name}-{style}.woff2"
            if path not in contents:
                raise ValueError(f"Missing font for combining marks: {path}")
    contents["sora-marks.css"] = mark_stylesheet(families)
    contents["README.txt"] += """
Punctuation, combining marks and joiners

Use sora.css alone for ordinary mixed-script text. Put a lang attribute on
each passage that needs script-specific punctuation spacing. Keep the
punctuation inside the same element. For example

    <span lang="am">፳–፴</span>
    <span lang="bo">དུ/རུ</span>

The zero-specificity language rules in sora.css reuse the same files.
If your own CSS overrides the language rules, or a passage inherits its
language, load this optional companion after sora.css.

    <link rel="stylesheet" href="sora-marks.css">

Use sora-run on a passage in one language. Include the punctuation in
the same element as the letters. This keeps punctuation and neighbouring
marks in one webfont so that the browser applies their spacing together.

    <span class="sora-run" lang="hi">(मैं यहाँ हूँ)</span>
    <span class="sora-run" lang="my">(ပေါ်)</span>
    <span class="sora-run" lang="he" dir="rtl">(וַ֚)</span>

Use sora-mark for a dotted circle, explicit joiner or variation selector.

    <span class="sora-mark" lang="he" dir="rtl">◌ַ</span>
    <span class="sora-mark" lang="hi">◌ि</span>
    <span class="sora-mark" lang="mr">र्‍य</span>
    <span class="sora-mark" lang="my">က‌ျ</span>

The language can also be inherited. Use mn-Mong for traditional Mongolian
and mnc for Manchu. The selectors in sora-marks.css list the language tags.
For mixed-script examples with no language tags, use the complete variable
WOFF2 files from the Multilingual Variable ZIP.
""".encode()
