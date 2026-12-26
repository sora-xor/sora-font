"""Compare the four clean builds against the published Sora Cuneiform fonts."""

from collections import Counter
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

LABELS = ("Linux-zip", "Linux-tar.gz", "macOS-zip", "macOS-tar.gz")
MANIFEST = "Sora-Cuneiform-fonts.sha256"
STYLES = ("Thin", "ExtraLight", "Light", "Regular", "Medium", "SemiBold", "Bold", "ExtraBold")
VARIABLES = {"Sora[wght].ttf", "Sora-Italic[wght].ttf"}
WEB = {name.replace(".ttf", ".woff2") for name in VARIABLES}
FONTS = {
    f"fonts/{ext}/Sora-{style}.{ext}"
    for ext in ("ttf", "otf", "woff2")
    for weight in STYLES
    for style in (weight, "Italic" if weight == "Regular" else weight + "Italic")
} | {f"fonts/variable/{name}" for name in VARIABLES} | {f"fonts/woff2/{name}" for name in WEB}


def inventory(source, names, expected):
    counts = Counter(names)
    duplicates = sorted(name for name, n in counts.items() if n > 1)
    if duplicates:
        raise ValueError(f"{source}: duplicate fonts {duplicates}")
    missing, extra = expected - counts.keys(), counts.keys() - expected
    if missing or extra:
        raise ValueError(f"{source}: missing fonts {sorted(missing)}, unexpected files {sorted(extra)}")


def published(release):
    suffixes = (".ttf", ".otf", ".woff2", ".woff", ".ttc", ".otc")
    with (
        ZipFile(release / "Sora-Cuneiform.zip") as full,
        ZipFile(release / "Sora-Cuneiform-Variable.zip") as small,
    ):
        # The tester can include copies of the two variable webfonts.
        copies = {f"docs/fonts/{name}": f"fonts/woff2/{name}" for name in WEB}
        for archive, expected in ((full, FONTS), (small, VARIABLES)):
            names = [n for n in archive.namelist() if not n.endswith("/")
                     and (n.startswith("fonts/") or n.lower().endswith(suffixes))]
            if archive is full:
                expected = expected | (copies.keys() & set(names))
            inventory(archive.filename, names, expected)
        fonts = {name: full.read(name) for name in sorted(FONTS)}
        for name in VARIABLES:
            if small.read(name) != fonts["fonts/variable/" + name]:
                raise ValueError(f"{small.filename}: different variable font {name}")
        for name, source in copies.items():
            if name in full.namelist() and full.read(name) != fonts[source]:
                raise ValueError(f"{full.filename}: different specimen font {name}")
        return fonts


def manifest(hashes):
    return "".join(f"{digest}  {name}\n" for name, digest in hashes.items()).encode("ascii")


def compare(release: Path, builds: Path, report: Path) -> None:
    fonts = published(release)
    hashes = {name: sha256(data).hexdigest() for name, data in fonts.items()}
    expected = manifest(hashes)
    supplied = release / MANIFEST
    if supplied.exists() and supplied.read_bytes() != expected:
        raise ValueError(f"{supplied} does not match the published fonts")

    columns = "\t".join(f"{label}_sha256" for label in LABELS)
    summary = [f"file\tbytes\trelease_sha256\t{columns}\tbyte_comparisons_passed\n"]
    results = {}
    failures = []
    for label in LABELS:
        out = builds / label / "out"
        if not out.is_dir():
            raise ValueError(f"Missing build directory: {out}")
        files = {"fonts/" + p.relative_to(out).as_posix(): p for p in out.rglob("*") if p.is_file()}
        inventory(out, files.keys(), FONTS)
        built = {}
        rows = ["file\tbuilt_sha256\tpublished_sha256\tbytes\tidentical\n"]
        for name, reference in fonts.items():
            data = files[name].read_bytes()
            digest = built[name] = sha256(data).hexdigest()
            identical = data == reference and digest == hashes[name]
            if not identical:
                failures.append(f"{label}/{name}")
            rows.append(f"{name}\t{digest}\t{hashes[name]}\t{len(data)}\t{identical}\n")
        results[label] = built, rows

    if failures:
        raise ValueError("Font mismatch: " + ", ".join(failures))
    for name, data in fonts.items():
        digests = "\t".join(built[name] for built, _ in results.values())
        summary.append(f"{name}\t{len(data)}\t{hashes[name]}\t{digests}\t{len(LABELS)}\n")
    for label, (built, rows) in results.items():
        dest = report / label
        dest.mkdir(exist_ok=True)
        (dest / "built.sha256").write_bytes(manifest(built))
        (dest / "comparison.tsv").write_bytes("".join(rows).encode("ascii"))
    (report / MANIFEST).write_bytes(expected)
    (report / "font-comparison.tsv").write_bytes("".join(summary).encode("ascii"))
