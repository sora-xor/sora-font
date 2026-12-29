"""Match the four archives and both release folders to the Windows and Office test inputs."""

import argparse
from hashlib import file_digest, sha256
import json
from zipfile import ZipFile

from build_coverage import KIT, ROOT
from check import files, require


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def manifest(text):
    rows = text.splitlines()
    data = {name: sha for sha, name in (line.split("  ", 1) for line in rows)}
    require(len(data) == len(rows), "Duplicate file in manifest")
    return data


def release(kit, copy):
    data = manifest((kit / "SHA256SUMS").read_text())
    for root in (kit, copy):
        require((root / "SHA256SUMS").read_bytes() == (kit / "SHA256SUMS").read_bytes(),
                f"Manifest mismatch in {root}")
        for name, value in data.items():
            require(digest(root / name) == value, f"Incorrect file in {root / name}")
    pack = kit.parent / (kit.name + "-SHA256SUMS")
    archives = manifest(pack.read_text())
    editions = {"": "", "-Cuneiform": "Cuneiform/", "-Web": "Web/", "-Variable": ""}
    require(set(archives) == {kit.name + key + ".zip" for key in editions}, "Unexpected archive list")
    for edition, prefix in editions.items():
        filename = kit.name + edition + ".zip"
        path = kit.parent / filename
        require(digest(path) == archives[filename], f"Stale archive {filename}")
        with ZipFile(path) as archive:
            listing = manifest(archive.read("SHA256SUMS").decode())
            require(sorted(archive.namelist()) == sorted([*listing, "SHA256SUMS"]), f"Wrong files in {filename}")
            for name, value in listing.items():
                require(sha256(archive.read(name)).hexdigest() == value, f"Corrupt {name} in {filename}")
            if edition == "-Variable":
                expected = {"fonts/" + p.as_posix(): data["fonts/" + p.as_posix()] for p, _, _ in files(True)}
                require({n: h for n, h in listing.items() if n.startswith("fonts/")} == expected,
                        "Variable fonts differ from full release")
            else:
                expected = {n[len(prefix):]: h for n, h in data.items()
                            if n.startswith(prefix) and n != prefix + "SHA256SUMS"}
                require(listing == expected, f"Contents of {filename} differ from full release")
    return data, dict(archives=archives, manifest_sha256=digest(kit / "SHA256SUMS"), files=len(data))


def windows(qa, data):
    desktop = {rel.as_posix(): data["fonts/" + rel.as_posix()] for rel, _, _ in files() if rel.suffix != ".woff2"}
    results = {}
    for arch in ("x64", "ARM64"):
        path = qa / "Windows" / arch / "fonts.sha256"
        tested = manifest(path.read_text())
        # The two unmerged reference fonts used for advance checks are test inputs only.
        require({n: h for n, h in tested.items() if not n.startswith("stage/")} == desktop,
                f"DirectWrite {arch} used a different desktop font set")
        results[arch] = dict(matched=len(desktop), tested_manifest_sha256=digest(path))
    return results


def office(qa, name, data):
    tested = qa / "Office" / (name + "-Office-Test.zip")
    report = json.loads((qa / "Office/Report.json").read_text())
    static = {n: h for n, h in data.items() if n.startswith("fonts/ttf/")}
    signature = sha256("".join(f"{h}  {n}\n" for n, h in sorted(static.items())).encode()).hexdigest()
    require(report["kit_sha256"] == digest(tested) and report["static_manifest_sha256"] == signature,
            "Office results belong to a different font kit")
    require(report["mode"] == "edit" and set(report["apps"]) == {"Word", "PowerPoint"}, "Missing Office edits")
    with ZipFile(tested) as archive:
        require(json.loads(archive.read("source.json"))["fonts"] == static, "Wrong static font list in Office kit")
        for filename, value in static.items():
            blob = archive.read(filename.replace("fonts/ttf/", "fonts/"))
            require(sha256(blob).hexdigest() == value, f"Different Office input {filename}")
    return dict(matched=len(static), tested_manifest_sha256=signature, kit_sha256=report["kit_sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-office", action="store_true", help="for a release without its own Office test")
    args = parser.parse_args()
    qa = ROOT / "output" / (KIT.name + "-QA")
    data, report = release(KIT, ROOT / "output" / KIT.name)
    report["DirectWrite"] = windows(qa, data)
    if not args.skip_office:
        report["Office"] = office(qa, KIT.name, data)
    print(json.dumps(report, indent=2))
