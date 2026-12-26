"""Use the same Sora webfont for each dotted circle, mark and joining sequence."""

# These are language tags, including script-specific subtags for Mongolian.
MARK_FAMILIES = {
    'latin-cyrillic': 'en pl ro tr uk ru kk ba sr bg be mn-Cyrl',
    'hebrew': 'he yi',
    'arabic-thaana': 'ar ur dv fa',
    'indic': 'hi mr ne sa bn',
    'thai': 'th',
    'tibetan': 'bo dz',
    'myanmar': 'my',
    'khmer': 'km',
    'mongolian': 'mn-Mong mnc',
    'ethiopic': 'am ti',
}


def mark_stylesheet():
    rules = ['''/* Optional companion to sora.css. Use <span class="sora-mark" lang="he">◌ַ</span>
   to demonstrate a combining mark on a dotted circle. The class also accepts
   inherited language tags. Each rule reuses the original webfont URL. */''']
    for name, languages in MARK_FAMILIES.items():
        family = f"Sora Mark {name}"
        for style in ('normal', 'italic'):
            rules.append(f'''@font-face {{
  font-family: "{family}";
  src: url("fonts/Sora-{name}-{style}.woff2") format("woff2");
  font-style: {style};
  font-weight: 100 800;
  font-display: swap;
}}''')
        selectors = ',\n'.join(f'.sora-mark:lang({lang})' for lang in languages.split())
        rules.append(selectors + ' {\n  font-family: "' + family + '", "Sora", sans-serif;\n}')
    return ('\n\n'.join(rules) + '\n').encode()


def add_mark_styles(contents):
    """Add opt-in, language-scoped CSS without any new font downloads."""
    for name in MARK_FAMILIES:
        for style in ("normal", "italic"):
            path = f"fonts/Sora-{name}-{style}.woff2"
            if path not in contents:
                raise ValueError(f"Missing font for combining marks: {path}")
    contents["sora-marks.css"] = mark_stylesheet()
    contents["README.txt"] += """
Combining marks and joiners

Use sora.css alone for ordinary paragraphs. For teaching examples with
dotted circles, explicit joiners or variation selectors, load this optional
companion after sora.css. It reuses the same webfonts.

    <link rel="stylesheet" href="sora-marks.css">

Wrap only the example in a span and specify its language. The browser
then uses one script font for the whole sequence, even when the example
starts with a dotted circle.

    <span class="sora-mark" lang="he" dir="rtl">◌ַ</span>
    <span class="sora-mark" lang="hi">◌ि</span>
    <span class="sora-mark" lang="mr">र्‍य</span>
    <span class="sora-mark" lang="my">က‌ျ</span>

The language can also be inherited. Use mn-Mong for traditional Mongolian
and mnc for Manchu. The selectors in sora-marks.css list the language tags.
For mixed-script examples with no language tags, use the complete variable
WOFF2 files from the Multilingual Variable ZIP.
""".encode()
