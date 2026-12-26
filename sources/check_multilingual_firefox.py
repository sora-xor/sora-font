"""Exercise the multilingual specimen in a full, static or on-demand web ZIP.

Requires Selenium 4, Firefox and geckodriver. Use --firefox and --driver for
standalone binaries. No user profile or system font installation is needed.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from selenium import webdriver
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.support.ui import WebDriverWait

from check_cyrillic import REQUIRED


def fallback(path, codes, width):
    """Distinctive rectangular control glyphs for detecting browser fallback."""
    name = path.stem
    glyphs = [".notdef", "bar"]
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(glyphs)
    font.setupCharacterMap({cp: "bar" for cp in codes})
    pen = TTGlyphPen(None)
    for x, y in [(0, 0), (0, 700), (width, 700), (width, 0)]:
        (pen.lineTo if x or y else pen.moveTo)((x, y))
    pen.closePath()
    font.setupGlyf({".notdef": TTGlyphPen(None).glyph(), "bar": pen.glyph()})
    font.setupHorizontalMetrics({glyph: (width + 50, 0) for glyph in glyphs})
    font.setupHorizontalHeader(ascent=800, descent=-200)
    font.setupNameTable({"familyName": name, "styleName": "Regular", "psName": name})
    font.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=2000)
    font.setupPost()
    font.save(path)


def unpack(archive, site):
    manifest = {}
    cmap = set()
    with ZipFile(archive) as release:
        split = b"unicode-range:" in release.read("sora.css")
        static_only = archive.name in {"Sora-Multilingual-Static-Web.zip", "Sora-Multilingual-Lightweight.zip"}
        modes = ["static"] if static_only else ["web"] if split else ["variable", "static"]
        for name in release.namelist():
            web = re.fullmatch(r"fonts/(?:woff2/)?Sora[A-Za-z\[\]-]*\.woff2", name)
            if not web and name not in ("Specimen.html", "sora.css", "sora-static.css"):
                continue
            target = site / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                out.write(release.read(name))
            manifest[name] = hashlib.sha256(target.read_bytes()).hexdigest()
            if web:
                with TTFont(target, lazy=True) as font:
                    if static_only and ("fvar" in font or "CFF " not in font or split):
                        raise ValueError(f"Expected a complete static CFF webfont in {name}")
                    actual = set(font.getBestCmap())
                    if not split and cmap and actual != cmap:
                        raise ValueError(f"Incompatible repertoire in {name}")
                    cmap.update(actual)
    expected = 18 if static_only else 28 if split else 21
    if len(manifest) != expected or not REQUIRED <= cmap or (static_only and len(cmap) != 4349):
        raise ValueError("Expected the complete full family or on-demand multilingual web kit")
    for n, width in enumerate((100, 1200)):
        fallback(site / f"Probe{n}.ttf", cmap, width)
    return {"modes": modes, "assets": manifest, "codepoints": len(cmap), "results": []}


def check(args, site):
    report = unpack(args.archive, site)
    options = webdriver.FirefoxOptions()
    options.add_argument("-headless")
    if args.firefox:
        options.binary_location = str(args.firefox.resolve())
    options.set_preference("layout.css.devPixelsPerPx", "1")
    script = Path(__file__).with_suffix(".js").read_text()
    errors = []
    env = os.environ.copy()
    if sys.platform == "darwin":
        # Headless Firefox checks its application support directory even when
        # geckodriver supplies an explicit profile. Keep both in scratch.
        home = site.parent / "home"
        (home / "Library/Application Support/Firefox/Profiles").mkdir(parents=True)
        (home / "Library/Caches/Firefox").mkdir(parents=True)
        (home / "Downloads").mkdir()
        env.update(HOME=str(home), CFFIXED_USER_HOME=str(home))
    service = Service(env=env, executable_path=args.driver, log_output=str(args.out / "driver.log"),
                      service_args=["--profile-root", str(site.parent)])
    with webdriver.Firefox(options=options, service=service) as browser:
        browser.set_script_timeout(90)
        report["firefox"] = browser.capabilities["browserVersion"]
        report["platform"] = browser.capabilities["platformName"]
        print(f"Firefox {report['firefox']} on {report['platform']}", flush=True)
        for mode in report["modes"]:
            browser.set_window_size(1400, 1010)
            browser.get((site / "Specimen.html").as_uri())
            browser.execute_script(script, mode, "".join(map(chr, sorted(REQUIRED))), report["codepoints"],
                                   report["modes"] == ["static"])
            result = WebDriverWait(browser, 600).until(lambda b: b.execute_script("return window.soraResult"))
            if "exception" in result:
                raise RuntimeError(result["exception"])
            if not browser.get_full_page_screenshot_as_file(str(args.out / f"{mode}.png")):
                raise RuntimeError("Failed to save proof")
            for width in [1400, 500]:
                browser.set_window_size(width, 1010)
                inner, overflow = browser.execute_script(
                    "return [innerWidth,document.documentElement.scrollWidth - innerWidth]")
                result.setdefault("viewports", []).append(inner)
                if overflow > 1:
                    result["errors"].append(f"{overflow}px overflow in {inner}px viewport")
            report["results"].append(result)
            errors.extend(result["errors"])
            print(mode, {k: v for k, v in result.items() if k not in ["errors", "languages"]},
                  len(result["languages"]), "languages,", len(result["errors"]), "errors", flush=True)
    (args.out / "firefox.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if errors:
        raise RuntimeError(f"{len(errors)} failures, first 10 follow\n" + "\n".join(errors[:10]))
    print("PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--driver", default=shutil.which("geckodriver"))
    parser.add_argument("--firefox", type=Path)
    args = parser.parse_args()
    if not args.driver:
        parser.error("Specify --driver or put geckodriver on PATH")
    args.driver = os.path.abspath(args.driver)
    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.out.resolve(), ignore_cleanup_errors=True) as temp:
        site = Path(temp) / "site"
        site.mkdir()
        check(args, site)


if __name__ == "__main__":
    main()
