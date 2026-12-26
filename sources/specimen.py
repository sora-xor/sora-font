"""Bundle the shared specimen with only the scripts in a particular release."""

from base64 import b64encode
from io import BytesIO
from pathlib import Path
import re
from urllib.parse import quote

from fontTools.ttLib import TTFont

from metadata import variable_name

DOCS = Path(__file__).resolve().parent.parent / "docs"


def read_core(name, *, amharic=False, armenian=False, bengali=False, burmese=False, cuneiform=False,
              devanagari=False, georgian=False, khmer=False, korean=False, mongolian=False, thaana=False, thai=False,
              tibetan=False, urdu=False):
    # Keep the website shared with builds that have supplementary scripts.
    options = {"amharic": amharic, "armenian": armenian, "bengali": bengali, "burmese": burmese,
               "cuneiform": cuneiform, "devanagari": devanagari, "georgian": georgian, "khmer": khmer, "korean": korean,
               "mongolian": mongolian, "thaana": thaana, "thai": thai, "tibetan": tibetan, "urdu": urdu}
    scripts = [name for name, enabled in options.items() if enabled]
    if len(scripts) > 1 and set(scripts) != {"thaana", "urdu"}:
        raise ValueError("Select one script for the standalone specimen")
    text = (DOCS / name).read_text(encoding="utf-8")
    for start, end in (("<!--", "-->"), ("/*", "*/")):
        begin = re.escape(start + " additional-scripts " + end)
        finish = re.escape(start + " /additional-scripts " + end)
        # Keep sections in document order, including interleaved Arabic,
        # Divehi and Urdu options in the combined edition.
        keep = re.compile(
            re.escape(start + " ") + "(" + "|".join(scripts) + ")" + re.escape(" " + end)
            + "(.*?)" + re.escape(start + " /") + r"\1" + re.escape(" " + end), re.S)

        def selected(match):
            return "".join(m.group(2) for m in keep.finditer(match.group())) if scripts else ""

        text = re.sub(begin + ".*?" + finish, selected, text, flags=re.S)
    if "additional-scripts" in text or re.search(r"Sora(JP|SC|TC|KR)", text):
        raise ValueError(f"Review supplemental assets in {name}")
    return text


def urdu_preview(asset):
    """Make a copy for text fields that clip to intrinsic font metrics.

    iOS WebKit ignores ascent/descent overrides in a single-line input.
    At a 3em height the baseline stays (1840 - 1160) / 2 = 340 units
    below the centre. Keep the downloadable fonts at their text metrics.
    """
    with TTFont(asset, recalcTimestamp=False) as font:
        hhea, os2 = font["hhea"], font["OS/2"]
        hhea.ascent = os2.sTypoAscender = os2.usWinAscent = 1840
        hhea.descent = os2.sTypoDescender = -1160
        os2.usWinDescent = 1160
        out = BytesIO()
        font.save(out)
    return out.getvalue()


def license_notice(terms):
    return '<script type="text/plain" id="license">' + terms + "</script>\n"


def inline_specimen(html, css, js, terms):
    """Inline the shared tester assets. The caller supplies the webfont URLs."""
    html = html.replace('<link rel="stylesheet" href="specimen.css">', "<style>" + css + "</style>")
    html = html.replace('<script defer src="specimen.js"></script>', "")
    html = html.replace("</body>", license_notice(terms) + "<script>" + js + "</script></body>")
    return html.replace("sora.svg", "data:image/svg+xml;base64," +
                        b64encode((DOCS / "sora.svg").read_bytes()).decode())


def bundle(fonts, license_file, *, amharic=False, armenian=False, bengali=False, burmese=False, cuneiform=False,
           devanagari=False, georgian=False, khmer=False, mongolian=False, thaana=False, thai=False,
           tibetan=False, urdu=False):
    scripts = dict(amharic=amharic, armenian=armenian, bengali=bengali, burmese=burmese, cuneiform=cuneiform,
                   devanagari=devanagari, georgian=georgian, khmer=khmer, mongolian=mongolian, thaana=thaana, thai=thai,
                   tibetan=tibetan, urdu=urdu)
    html = read_core("index.html", **scripts)
    html = re.sub(r'<meta name="description" .*?>',
                  '<meta name="description" content="Try Sora in Latin and Cyrillic with eight weights, '
                  'italics, tabular figures and a slashed zero.">', html)
    html = re.sub(r'<span id="counter">.*?</span>', '<span id="counter">01 / 07</span>', html)
    if amharic:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="am">')
        html = html.replace('value="Sora" maxlength=', 'lang="am" value="ሰማያዊ ሰማይ" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Amharic, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Amharic · አማርኛ").replace("01 / 07", "01 / 14")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the curves of <span lang="am">ሀ</span> '
                            'and Latin U. Each row of the Amharic chart shows the seven orders of one consonant.')
        html = html.replace(">Sora Variable <span>", ">Sora Amharic Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Amharic Italic Variable <span>")
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
    if armenian:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="hy">')
        html = html.replace('value="Sora" maxlength=', 'lang="hy" value="Կապույտ երկինք" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Armenian, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora Armenian · Հայերեն").replace("01 / 07", "01 / 12")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the shapes of Armenian '
                            '<span lang="hy">Օօ</span> and Latin Oo, or try <span lang="hy">Երևան</span> beside Yerevan.')
        html = html.replace(">Sora Variable <span>", ">Sora Armenian Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Armenian Italic Variable <span>")
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
    if bengali:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="bn">')
        html = html.replace('value="Sora" maxlength=', 'lang="bn" value="নীল আকাশ" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Bengali, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora Bengali · বাংলা").replace("01 / 07", "01 / 14")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the conjuncts in <span lang="bn">শিক্ষা</span> '
                            'and <span lang="bn">বন্ধু</span>, or align Bengali and English digits with tabular figures.')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
        html = html.replace(">Sora Variable <span>", ">Sora Bengali Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Bengali Italic Variable <span>")
    if burmese:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="my">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Burmese, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Burmese").replace("01 / 07", "01 / 14")
        html = html.replace('value="Sora" maxlength=', 'lang="my" value="မင်္ဂလာပါ" maxlength=')
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the Burmese letter <span lang="my">ဝ</span> '
                            'with the lowercase o. Both have short straight sides and broad curves.')
    if urdu:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="ur">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Urdu, Arabic, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Urdu · اردو").replace("01 / 07", "02 / 12")
    if cuneiform:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="sux">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in cuneiform, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Cuneiform").replace("01 / 07", "08 / 09")
        html = html.replace('value="Sora" maxlength=', 'lang="sux" value="𒀭𒂗𒆠" maxlength=')
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", "Sora covers 1,638 cuneiform characters. "
                            "Use the arrow keys to browse signs in the glyph grid.")
        # Keep the license available offline and avoid sending readers to a
        # different edition of Sora for the desktop fonts.
        html = html.replace('<a href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt">'
                            'SIL Open Font License</a>.', 'SIL Open Font License. '
                            'The desktop fonts are in the Sora Cuneiform archives.')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/tree/master/fonts">'
                            'All formats <span>GitHub</span><svg class="diagonal" aria-hidden="true">'
                            '<use href="#arrow"/>', f'download="OFL.txt" href="{license_uri}">'
                            'Font license <span>TXT</span><svg aria-hidden="true"><use href="#download-arrow"/>')
    if devanagari:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="hi">')
        html = html.replace('value="Sora" maxlength=', 'lang="hi" value="नीला आकाश" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Devanagari, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora Devanagari · देवनागरी").replace("01 / 07", "01 / 13")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the curves of <span lang="hi">०</span> '
                            'and the lowercase o. Try the samples in <a href="?lang=hi">Hindi</a>, '
                            '<a href="?lang=mr">Marathi</a> and <a href="?lang=ne">Nepali</a>.')
        html = html.replace(">Sora Variable <span>", ">Sora Devanagari Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Devanagari Italic Variable <span>")
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
    if georgian:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="ka">')
        html = html.replace('value="Sora" maxlength=', 'lang="ka" value="ლურჯი ცა" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Georgian, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora Georgian · ქართული").replace("01 / 07", "01 / 12")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the arches of <span lang="ka">ი</span> and '
                            '<span lang="ka">ო</span> with the curves of the lowercase o. '
                            'See the Mtavruli capitals in <span lang="ka">ᲡᲐᲥᲐᲠᲗᲕᲔᲚᲝ</span>.')
        html = html.replace(">Sora Variable <span>", ">Sora Georgian Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Georgian Italic Variable <span>")
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
    if khmer:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="km">')
        html = html.replace('value="Sora" maxlength=', 'lang="km" value="អក្សរខ្មែរ" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Khmer, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Khmer").replace("01 / 07", "01 / 12")
    if mongolian:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="mn-Mong">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in traditional Mongolian, Cyrillic and Latin")
        html = html.replace("Sora — Interactive type specimen", "Sora — Mongolian").replace("01 / 07", "03 / 13")
        html = html.replace('value="Sora" maxlength=', 'lang="mn-Mong" value="ᠮᠣᠩᠭᠣᠯ" maxlength=')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace('href="https://github.com/sora-xor/sora-font/tree/master/fonts"',
                            'href="https://github.com/sora-xor/sora-font/tree/master/output/Sora-Mongolian"')
        html = html.replace("All formats <span>GitHub", "Mongolian edition <span>GitHub")
    if thaana and not urdu:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="dv">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Divehi, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Divehi").replace("01 / 07", "02 / 09")
        html = html.replace('value="Sora" maxlength=', 'lang="dv" value="ދިވެހި ބަސް" maxlength=')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
        html = html.replace(">Sora Variable <span>", ">Sora Divehi Variable <span>")
        html = html.replace(">Sora Italic Variable <span>", ">Sora Divehi Italic Variable <span>")
    if thai:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="th">')
        html = html.replace('value="Sora" maxlength=', 'lang="th" value="ท้องฟ้าสีคราม" maxlength=')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Thai, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Thai · ภาษาไทย").replace("01 / 07", "01 / 14")
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare <span lang="th">ฟ้า</span> and '
                            '<span lang="th">น้ำ</span> to see how the same tone mark fits beside a tall '
                            'stem or above a vowel.')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
    if tibetan:
        html = html.replace('<html lang="en">', '<html lang="en" data-sample="bo">')
        html = html.replace("Try Sora in Latin and Cyrillic", "Try Sora in Tibetan, Dzongkha, Latin and Cyrillic")
        html = html.replace("Sora — Interactive type specimen", "Sora — Tibetan").replace("01 / 07", "02 / 11")
        html = html.replace('value="Sora" maxlength=', 'lang="bo" value="ནམ་མཁའ་སྔོན་པོ།" maxlength=')
        html = html.replace("Sora means sky in Japanese. Its open counters and tall lowercase letters "
                            "keep text clear at small sizes.", 'Compare the stacked consonants in '
                            '<span lang="bo">སྒྲུ</span> or the matching widths of the Tibetan '
                            'and Latin tabular figures.')
        license_uri = "data:text/plain;charset=utf-8," + quote(license_file.read_text(encoding="utf-8"))
        html = html.replace('href="https://github.com/sora-xor/sora-font/blob/master/OFL.txt"',
                            f'download="OFL.txt" href="{license_uri}"')
        html = html.replace("All formats <span>GitHub", "Full Sora family <span>GitHub")
    css = read_core("specimen.css", **scripts)
    js = read_core("specimen.js", **scripts)
    proof = read_core("proof.html")
    files = {"docs/index.html": html.encode(), "docs/specimen.css": css.encode(),
             "docs/specimen.js": js.encode(), "docs/sora.svg": DOCS / "sora.svg",
             "docs/proof.html": proof.encode()}
    terms = license_file.read_text(encoding="utf-8")
    html = inline_specimen(html, css, js, terms)
    proof = proof.replace("</body>", license_notice(terms) + "</body>")
    for italic in (False, True):
        name = variable_name(italic) + ".woff2"
        asset = fonts / "woff2" / name
        files["docs/fonts/" + name] = asset
        if urdu:
            preview = name.replace("Sora", "SoraUrduPreview", 1)
            url = "fonts/" + quote(preview)
            if url not in html:
                raise ValueError(f"Missing Urdu editor font reference to {url}")
            data = urdu_preview(asset)
            files["docs/fonts/" + preview] = data
            html = html.replace(url, "data:font/woff2;base64," + b64encode(data).decode())
        path = "fonts/" + quote(name)
        html = html.replace(f'download href="{path}"', f'download="{name}" href="{path}"')
        if path not in html or path not in proof:
            raise ValueError(f"Missing webfont reference to {path}")
        uri = "data:font/woff2;base64," + b64encode(asset.read_bytes()).decode()
        if cuneiform:
            # WebKit treats neighbouring file: URLs as different origins and
            # otherwise opens the font instead of honouring the download.
            files["docs/index.html"] = files["docs/index.html"].replace(
                f'download href="{path}"'.encode(), f'download="{name}" href="{uri}"'.encode())
        html = html.replace(path, uri)
        proof = proof.replace(path, uri)
    return html, proof, files
