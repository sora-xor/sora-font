"""Package an offline Windows and Word smoke test from the released static ZIP."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "sources/windows"
VERSION = "2.101"
ARCHITECTURES = {"x86_64": 0x8664, "aarch64": 0xAA64}
TARGET = f"SoraTC-{VERSION}-Windows-Word-Test"
FILES = ("check_tc_gdi.ps1", "check_tc_print.ps1", "check_tc_word.ps1", "check_tc_word_xps.ps1",
         "check_tc_word_pdf.py", "check_tc_word_ink.py", "tc_word_cases.json",
         "run_tc_word_tests.ps1", "Test-SoraTC.cmd")


def windows_text(data):
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def compile_probe(directory, architecture, source):
    path = directory / f"tc-{architecture}.exe"
    subprocess.run(["zig", "c++", "-target", architecture + "-windows-gnu", "-std=c++17",
                    "-fno-rtti", "-fno-exceptions", "-nostdlib++", "-municode", "-O2", "-s",
                    str(source), "-o", str(path)], check=True)
    exe = path.read_bytes()
    start = unpack_from("<I", exe, 60)[0]
    if (exe[:2] != b"MZ" or exe[start:start+4] != b"PE\0\0"
            or unpack_from("<H", exe, start+4)[0] != ARCHITECTURES[architecture]):
        raise ValueError("Unexpected PE architecture")
    return exe


def package(release, output):
    source = release.read_bytes()
    if release.with_suffix(".zip.sha256").read_text().split() != [sha256(source).hexdigest(), release.name]:
        raise ValueError("Static release checksum mismatch")
    files = {name: windows_text((WINDOWS / name).read_bytes()) for name in FILES}
    cases = json.loads(files["tc_word_cases.json"])
    expected = {f"SoraTC{ext}-{style}.ttf" for ext in ("", "Ext")
                for style in ("Regular", "Bold", "Italic", "BoldItalic")}
    if len(cases) != 8 or {row["File"] for row in cases} != expected:
        raise ValueError("Word cases do not cover the full Windows release")
    with ZipFile(release) as z:
        if z.read("Desktop/SoraTC-Regular.ttf")[:4] != b"\0\1\0\0":
            raise ValueError("Unexpected desktop format")
        for name in expected:
            files["Desktop/" + name] = z.read("Desktop/" + name)
        files["OFL.txt"] = z.read("OFL.txt")
    files["README.txt"] = b"\xef\xbb\xbf" + windows_text((WINDOWS / "SoraTC-Word-README.txt").read_bytes())
    wrapper = (WINDOWS / "check_tc_windows.ps1").read_text()
    files["probe.cpp"] = wrapper.split("$source = @'\n", 1)[1].split("\n'@", 1)[0].encode("ascii")
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as folder:
        tmp = Path(folder)
        cpp = tmp / "probe.cpp"
        cpp.write_bytes(files["probe.cpp"])
        for arch in ARCHITECTURES:
            files[f"tc-{arch}.exe"] = compile_probe(tmp, arch, cpp)
        files["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\r\n"
                                     for name, data in sorted(files.items())).encode("ascii")
        archive = tmp / (TARGET + ".zip")
        with ZipFile(archive, "w") as z:
            for name, data in sorted(files.items()):
                info = ZipInfo(TARGET + "/" + name, (2026, 12, 26, 0, 0, 0))
                info.external_attr = 0o100644 << 16
                z.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=4)
        with ZipFile(archive) as z:
            if len(z.namelist()) != len(files) or any(z.read(TARGET + "/" + n) != d for n, d in files.items()):
                raise ValueError("Archive verification failed")
        digest = sha256(archive.read_bytes()).hexdigest()
        destination = output / archive.name
        archive.replace(destination)
        destination.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
        print(destination, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, default=ROOT / f"dist/SoraTC-{VERSION}-Windows.zip")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package(args.release.resolve(), args.output.resolve())
