"""Validate one Sora Windows Office proof run against its original kit.

Use --kit and --results with ZIPs or directories. No Office application is
needed here. This checks the contents of the proofs, not their provenance.
"""

import argparse
import hashlib
import json
import re
import stat
import sys
import xml.etree.ElementTree as ET
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fontTools.ttLib import TTFont
from pypdf import PdfReader

# Only import the checker shipped alongside this script. Never run code from
# the archive under test, even when it contains its own sources directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import check_office_pdf as legacy  # noqa: E402


FAMILIES = tuple(f"Sora {weight} Office" for weight in legacy.FAMILIES) + ("Sora",)
CASES = [(family, style) for family in FAMILIES for style in legacy.STYLES]
BASHKIR = ("Башҡорт теле", "Әә Ғғ Ҙҙ Ҡҡ Ңң Өө Ҫҫ Үү Һһ", "₺ ₽ ₸ ₮ ₴ ₹ ₩ ₿")
PROBES = legacy.STROKES + "ӘәҒғҘҙҠҡҢңӨөҪҫҮү"
MAX_SIZE = 256 * 1024 * 1024
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def member(name):
    parts = name.split("/")
    require(name and not any(p in ("", ".", "..") for p in parts)
            and not any(c in name for c in ("\\", ":", "\x00")), f"unsafe path {name!r}")
    return name


def bundle(source, anchor=None):
    """Read bounded archives without extracting or following links."""
    files = {}
    seen = set()
    total = 0

    def add(name, size, read):
        nonlocal total
        key = member(name).casefold()
        require(key not in seen, f"duplicate member {name!r}")
        seen.add(key)
        total += size
        require(total <= MAX_SIZE and len(seen) <= 5000, "bundle exceeds proof size limits")
        data = read()
        require(len(data) == size, f"incomplete file {name!r}")
        files[name] = data

    if isinstance(source, Path) and source.is_dir():
        for path in source.rglob("*"):
            require(not path.is_symlink() and not path.is_junction(), f"unexpected link {path}")
            if path.is_file():
                add(path.relative_to(source).as_posix(), path.stat().st_size, path.read_bytes)
    else:
        with ZipFile(source) as archive:
            for item in archive.infolist():
                require(not stat.S_ISLNK(item.external_attr >> 16), f"linked member {item.filename}")
                require(item.orig_filename == item.filename, "ambiguous ZIP member name")
                if item.is_dir():
                    member(item.filename[:-1])
                    continue
                add(item.filename, item.file_size, lambda: archive.read(item))

    if anchor and anchor not in files:
        roots = [name[:-len(anchor)] for name in files if name.endswith("/" + anchor)]
        require(len(roots) == 1, f"expected one folder containing {anchor}")
        root = roots[0]
        files = {name[len(root):]: data for name, data in files.items() if name.startswith(root)}
    return files


def manifest(data):
    checksums = {}
    for line in data.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?(.+)", line)
        require(match, f"invalid SHA256SUMS line {line!r}")
        name = member(match[2].replace("\\", "/").removeprefix("./"))
        require(name not in checksums, f"duplicate digest for {name}")
        checksums[name] = match[1].lower()
    return checksums


def reference_path(family, style):
    prefix = "fonts/ttf" if family == "Sora" else f"Office/{family}"
    return f"{prefix}/" + f"{family}-{style}.ttf".replace(" ", "")


def check_kit(kit):
    sums = manifest(kit["SHA256SUMS"])
    require(kit["OFL.txt"].strip(), "missing license")
    refs = {reference_path(*case) for case in CASES}
    for name in refs | {"OFL.txt"}:
        require(name in sums, f"kit manifest omitted {name}")
    for name, expected in sums.items():
        require(name in kit and hashlib.sha256(kit[name]).hexdigest() == expected,
                f"kit checksum mismatch for {name}")
    return {name: sums[name] for name in refs}


def expected_text(family, style):
    rows = [f"{family} / {style}", legacy.SAMPLE, "AV To WA Yo 0123456789", legacy.SAMPLE]
    if family == "Sora":
        rows[1:1] = BASHKIR
    return legacy.compact("".join(rows))


def check_text(text, index, label):
    expected = expected_text(*CASES[index])
    require(legacy.compact(text) == expected,
            f"{label} {index + 1} has missing, extra or misordered proof text")


def xml(files, name):
    data = files[name]
    require(b"<!DOCTYPE" not in data.replace(b"\x00", b"").upper(), f"DOCTYPE in {name}")
    return ET.fromstring(data)


def check_rows(pages, label):
    require(len(pages) == len(CASES), f"expected {len(CASES)} {label}s, got {len(pages)}")
    for index, runs in enumerate(pages):
        text = "".join(t for t, size in runs)
        check_text(text, index, label)
        if CASES[index][0] == "Sora":
            # Word uses half-points, PowerPoint uses hundredths of a point.
            # A row can be split into many runs by Office's language detection.
            sizes = [size for t, size in runs for ch in legacy.compact(t)]
            extra = legacy.compact("".join(BASHKIR))
            start = legacy.compact(text).index(extra)
            require(all(size == 16 for size in sizes[start:start + len(extra)]),
                    f"{label} {index + 1} needs 16 pt Bashkir and currency rows")


def check_word(data):
    files = bundle(BytesIO(data))
    doc = xml(files, "word/document.xml")
    require(doc.tag == W + "document", "invalid Word document")
    pages = [[]]
    for paragraph in doc.findall(f"./{W}body/{W}p"):
        before = paragraph.find(f"./{W}pPr/{W}pageBreakBefore")
        if before is not None and before.get(W + "val") not in ("0", "false", "off"):
            pages.append([])
        for run in paragraph.iter(W + "r"):
            size = run.find(f"./{W}rPr/{W}sz")
            points = float(size.get(W + "val")) / 2 if size is not None else None
            for node in run:
                if node.tag == W + "br" and node.get(W + "type") == "page":
                    pages.append([])
                elif node.tag == W + "t":
                    pages[-1].append((node.text or "", points))
    check_rows(pages, "Word page")


def check_powerpoint(data):
    files = bundle(BytesIO(data))
    doc = xml(files, "ppt/presentation.xml")
    links = xml(files, "ppt/_rels/presentation.xml.rels")
    require(doc.tag == P + "presentation", "invalid PowerPoint presentation")
    targets = {}
    for link in links:
        if link.attrib["Type"].endswith("/slide"):
            require(link.get("TargetMode") != "External", "external slide")
            target = link.attrib["Target"]
            name = target[1:] if target.startswith("/") else "ppt/" + target
            require(link.attrib["Id"] not in targets, "duplicate PowerPoint slide relationship")
            targets[link.attrib["Id"]] = member(name)
    pages = []
    for item in doc.findall(f"./{P}sldIdLst/{P}sldId"):
        slide = xml(files, targets[item.attrib[R + "id"]])
        require(slide.tag == P + "sld", "invalid PowerPoint slide")
        runs = []
        for paragraph in slide.iter(A + "p"):
            default = paragraph.find(f"./{A}pPr/{A}defRPr")
            for run in paragraph.findall(A + "r"):
                props = run.find(A + "rPr")
                size = props.get("sz") if props is not None else None
                if size is None and default is not None:
                    size = default.get("sz")
                runs.append((run.findtext(A + "t", ""), float(size) / 100 if size else None))
        pages.append(runs)
    check_rows(pages, "PowerPoint slide")


def check_multilingual(page, reference, style):
    """Match each sampled character to the subset that actually painted its run."""
    used = {}
    allowed = {legacy.face_name(f"Sora-{style}")}
    if style == "Regular":
        allowed.add("sora")

    def collect(text, _cm, _tm, font, _size):
        if not text.strip():
            return
        descendant = font["/DescendantFonts"][0].get_object() if "/DescendantFonts" in font else font
        require(legacy.face_name(descendant["/BaseFont"]) in allowed, "unexpected PDF descendant face")
        stream = descendant["/FontDescriptor"]["/FontFile2"]
        used.setdefault(id(stream), (stream, set()))[1].update(set(text) & set(PROBES))

    text = page.extract_text(visitor_text=collect)
    with TTFont(BytesIO(reference)) as source:
        cmap = source.getBestCmap()
        probes = {c: legacy.signature(source, cmap[ord(c)]) for c in PROBES}
        require(all(probes.values()), "reference font is missing simple probe outlines")
        for stream, chars in used.values():
            with TTFont(BytesIO(stream.get_data())) as embedded:
                # Some Office subsetters omit the name table entirely.
                if "name" in embedded:
                    ps = embedded["name"].getDebugName(6)
                    if ps:
                        require(legacy.face_name(ps) in allowed, f"unexpected embedded name {ps}")
                if not chars:
                    continue
                shapes = {legacy.signature(embedded, n) for n in embedded.getGlyphOrder()}
                missing = sorted(c for c in chars if probes[c] not in shapes)
                require(not missing, f"mismatched embedded outlines for {''.join(missing)}")
    return text


def check_pdf(data, kit, label):
    pdf = PdfReader(BytesIO(data))
    require(len(pdf.pages) == len(CASES), f"{label} requires {len(CASES)} pages")
    for index, (family, style) in enumerate(CASES):
        page = pdf.pages[index]
        reference = kit[reference_path(family, style)]
        try:
            legacy.check_page(page, BytesIO(reference), family, style)
            text = (check_multilingual(page, reference, style)
                    if family == "Sora" else page.extract_text())
            check_text(text, index, label)
        except Exception as exc:
            raise ValueError(f"{label} page {index + 1}, {family} {style}: {exc}") from exc


def verify(kit_path, results_path):
    kit = bundle(kit_path, "SHA256SUMS")
    results = bundle(results_path, "run.json")
    sums = check_kit(kit)
    report = json.loads(results["run.json"].decode("utf-8-sig"))
    require(isinstance(report, dict), "expected an object in run.json")
    require(report.get("status") == "EXPORTED" and report.get("errors") == [],
            f"Office export failed or incomplete, reported errors {report.get('errors')!r}")
    require(report.get("cases") == len(CASES), "expected 20 exported cases in run.json")
    for key in ("windows", "word", "powerpoint"):
        require(isinstance(report.get(key), str) and report[key].strip(), f"missing {key} version")
    require(manifest(results["fonts.sha256"]) == sums, "run font digests differ from kit")
    check_word(results["Sora-Word.docx"])
    check_powerpoint(results["Sora-PowerPoint.pptx"])
    for name in ("Sora-Word.pdf", "Sora-PowerPoint.pdf"):
        check_pdf(results[name], kit, name)
        print(f"PASS {name} ({len(CASES)} pages, names, text and embedded outlines)")
    print("PASS Word and PowerPoint sources, kit integrity and font checksums")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    try:
        verify(args.kit, args.results)
    except Exception as exc:
        parser.exit(1, f"FAIL {type(exc).__name__}: {exc}\n")


if __name__ == "__main__":
    main()
