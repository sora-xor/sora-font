"""Exercise the shipped Sora CSS in the installed macOS Safari application.

Run with the full ZIP or the on-demand Web ZIP. Only the test, CSS and
WOFF2s are exposed on a short-lived, loopback-only server with a random URL.
No WebDriver, Remote Automation or Safari preferences are required.
"""

import argparse
import base64
import hashlib
import json
import re
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont


SAMPLES = [
    ("en", "English", "Bright skies at dawn"),
    ("pl", "Polish", "Świt nad Wisłą"),
    ("tr", "Turkish", "Gökyüzü açık"),
    ("uk", "Ukrainian", "Ки́їв · Украї́на · її́"),
    ("ru", "Russian", "молоко́ · ё́ж · ф́"),
    ("kk", "Kazakh", "Таңғы аспан"),
    ("ba", "Bashkir", "Ҡояш байыны"),
    ("mn", "Mongolian", "Үүлгүй хөх тэнгэр"),
    ("hy", "Armenian", "Երկինքը պարզ է։"),
    ("ka", "Georgian", "ქართული ენა"),
    ("am", "Amharic", "ሰማዩ ጥርት ብሏል።"),
    ("he", "Hebrew", "שָׁלוֹם עוֹלָם"),
    ("ar", "Arabic", "السَّمَاءُ صَافِيَةٌ"),
    ("ur", "Urdu", "نیلا آسمان"),
    ("dv", "Divehi", "ދިވެހި ބަސް"),
    ("hi", "Hindi", "खिड़की से चाँद दिखा।"),
    ("bn", "Bengali", "বাংলা যুক্তাক্ষর"),
    ("my", "Burmese", "ကြည့်ရှု ရွှေ မြန်မာစာ"),
    ("km", "Khmer", "ភាសាខ្មែរ។"),
    ("th", "Thai", "ท้องฟ้าสีคราม"),
    ("bo", "Tibetan", "བོད་ཡིག"),
    ("dz", "Dzongkha", "རྫོང་ཁ"),
    ("sux", "Sumerian", "𒀭𒂗𒆠"),
    ("akk", "Akkadian", "𒀝𒅗𒁺"),
    ("uga", "Ugaritic", "𐎀𐎁𐎂𐎃"),
    ("peo", "Old Persian", "𐎭𐎠𐎼𐎹𐎺𐎢𐏁"),
    ("mn-Mong", "Traditional Mongolian", "ᠮᠣᠩᠭᠣᠯ ᠪᠢᠴᠢᠭ"),
    ("mnc", "Manchu", "ᠮᠠᠨᠵᡠ ᡥᡝᡵᡤᡝᠨ"),
]


def fallback_control(codepoints):
    """A conspicuous, unusually wide block for every tested code point."""
    builder = FontBuilder(1000, isTTF=True)
    names = [".notdef", "block"]
    builder.setupGlyphOrder(names)
    builder.setupCharacterMap({cp: "block" for cp in codepoints})
    pen = TTGlyphPen(None)
    pen.moveTo((0, 0))
    for point in ((0, 800), (1500, 800), (1500, 0)):
        pen.lineTo(point)
    pen.closePath()
    builder.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "block": pen.glyph()})
    builder.setupHorizontalMetrics({name: (1600, 0) for name in names})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupNameTable({"familyName": "Sora QA Control", "styleName": "Regular"})
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    output = BytesIO()
    builder.save(output)
    return output.getvalue()


def assets(archive, compare=None):
    with ZipFile(archive) as z:
        fonts = {name: z.read(name) for name in z.namelist()
                 if re.fullmatch(r"fonts/(?:woff2/)?Sora[-a-zA-Z0-9\[\]]*\.woff2", name)}
        static = "sora-static.css" in z.namelist()
        sheet = z.read("sora.css")
        if static:
            sheet += b"\n" + z.read("sora-static.css").replace(b'"Sora"', b'"SoraStatic"')
    if len(fonts) != (18 if static else 26 if "unicode-range" in sheet.decode() else 2):
        raise ValueError("Incomplete web font set")
    codes = set()
    for data in fonts.values():
        with TTFont(BytesIO(data), lazy=True) as font:
            codes.update(font.getBestCmap())
    if len(codes) not in (3231, 4349):
        raise ValueError(f"Review sample coverage for {len(codes)} code points")
    samples = [row for row in SAMPLES if len(codes) == 4349 or row[0] not in ("hy", "ka", "am", "hi", "bn", "th")]
    used = {ord(c) for _, _, text in samples for c in text}
    if used - codes:
        raise ValueError(f"Missing sample code points {used - codes}")
    payload = {"samples": samples, "static": static, "count": len(fonts), "codes": len(codes)}
    controls = {}
    if compare:
        if len(fonts) != 26:
            raise ValueError("Use --compare with the on-demand web ZIP")
        with ZipFile(compare) as z:
            for style, suffix in (("normal", ""), ("italic", "-Italic")):
                data = z.read(f"fonts/woff2/Sora{suffix}[wght].woff2")
                controls[f"reference-{style}.woff2"] = ("font/woff2", data)
        payload["compare"] = True
    html = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    return {"": ("text/html; charset=utf-8", html.replace("/*CONFIG*/", json.dumps(payload)).encode()),
            **controls, "sora.css": ("text/css", sheet), "control.ttf": ("font/ttf", fallback_control(used)),
            **{name: ("font/woff2", data) for name, data in fonts.items()}}


def verify_differences(content, result):
    """Require exact shaping and unhinted geometry for every changed raster."""
    import ots
    import uharfbuzz as hb
    from fontTools.pens.recordingPen import RecordingPen
    from tempfile import TemporaryDirectory

    cache = {}

    def load(key):
        if key not in cache:
            with TemporaryDirectory() as tmp:
                source, output = Path(tmp) / "source.woff2", Path(tmp) / "checked.ttf"
                source.write_bytes(content[key][1])
                ots.sanitize(str(source), str(output), check=True, capture_output=True)
                cache[key] = hb.Font(hb.Face(output.read_bytes()))
        return cache[key]

    def shape(font, lang, text, weight):
        font.set_variations({"wght": weight})
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.language = lang
        hb.shape(font, buf)
        glyphs = []
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            if not info.codepoint:
                raise ValueError(f"Missing glyph in {text}")
            pen = RecordingPen()
            font.draw_glyph_with_pen(info.codepoint, pen)
            glyphs.append((info.cluster, pos.x_advance, pos.y_advance, pos.x_offset, pos.y_offset, pen.value))
        return glyphs

    texts = {lang: text for lang, _, text in SAMPLES}
    cmaps = {}
    for name, (_, data) in content.items():
        if name.startswith("fonts/"):
            with TTFont(BytesIO(data), lazy=True) as font:
                cmaps[name] = set(font.getBestCmap())
    stats = {"runs": 0, "glyphs": 0, "max_ink_fraction": 0}
    for row in result.get("comparisons", []):
        if not row["delta"]:
            continue
        _, italic, weight, lang = row["id"].split("/")
        style = "italic" if italic == "true" else "normal"
        text = texts[lang]
        candidates = [name for name, codes in cmaps.items()
                      if name.endswith(f"-{style}.woff2") and set(map(ord, text)) <= codes]
        if len(candidates) != 1:
            result["errors"].append(f"Review differing raster {row['id']} across multiple faces")
            continue
        actual = shape(load(candidates[0]), lang, text, int(weight))
        reference = shape(load(f"reference-{style}.woff2"), lang, text, int(weight))
        if actual != reference:
            result["errors"].append(f"Changed outlines or positioning for {row['id']}")
        stats["runs"] += 1
        stats["glyphs"] += len(actual)
        stats["max_ink_fraction"] = max(stats["max_ink_fraction"], row["delta"] / row["total"])
    result["geometryChecks"] = stats


def run(archive, out, compare):
    content = assets(archive, compare)
    prefix = "/" + secrets.token_urlsafe(24) + "/"
    ready = threading.Event()
    result = {}
    served = set()

    class Handler(BaseHTTPRequestHandler):
        def handle(self):
            # Safari may drop a speculative connection before requesting a file.
            try:
                super().handle()
            except ConnectionResetError:
                pass

        def log_message(self, *args):
            pass

        def do_GET(self):
            path = unquote(self.path)
            if path == prefix + "downloads":
                files = {key: len(content[key][1]) for key in sorted(served) if key.endswith(".woff2")}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(json.dumps(files).encode())
                return
            if not path.startswith(prefix) or path[len(prefix):] not in content:
                self.send_error(404)
                return
            name = path[len(prefix):]
            media, data = content[name]
            served.add(name)
            self.send_response(200)
            self.send_header("Content-Type", media)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            size = int(self.headers.get("Content-Length", 0))
            if self.path != prefix + "result" or not 0 < size < 8_000_000:
                self.send_error(400)
                return
            result.update(json.loads(self.rfile.read(size)))
            self.send_response(204)
            self.end_headers()
            ready.set()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}{prefix}"
        subprocess.run(["open", "-g", "-a", "Safari", url], check=True)
        if not ready.wait(480):
            raise TimeoutError(f"No Safari response. Loaded {len(served)} of {len(content)} assets.")
        server.shutdown()
    out.mkdir(parents=True, exist_ok=True)
    if "proof" in result:
        (out / "Safari.png").write_bytes(base64.b64decode(result.pop("proof").split(",")[1], validate=True))
    if compare:
        result["referenceFiles"] = {name: hashlib.sha256(data).hexdigest() for name, (_, data) in content.items()
                                    if name.startswith("reference-")}
        if len(result.get("comparisons", [])) != len(result.get("runs", [])):
            result["errors"].append("Incomplete reference comparison")
        verify_differences(content, result)
    result["archive"] = archive.name
    result["sha256"] = hashlib.sha256(archive.read_bytes()).hexdigest()
    result["files"] = {name: hashlib.sha256(content[name][1]).hexdigest() for name in sorted(served)
                       if name.startswith("fonts/") and name.endswith(".woff2")}
    result["version"] = subprocess.check_output(["safaridriver", "--version"], text=True).strip()
    if set(content) - served:
        result["errors"].append(f"Unrequested assets {sorted(set(content) - served)}")
    if "Version/" not in result["ua"] or "Safari/" not in result["ua"]:
        result["errors"].append("Expected Safari")
    (out / "Safari.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(result["version"], archive.name, result.get("summary"), len(result["errors"]), "errors")
    if result["errors"]:
        raise SystemExit(str(result["errors"][:10]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", type=Path, default=Path(".build/multilingual-safari"))
    parser.add_argument("--compare", type=Path, help="Full or variable ZIP to compare with an on-demand web kit")
    args = parser.parse_args()
    run(args.archive, args.out, args.compare)
