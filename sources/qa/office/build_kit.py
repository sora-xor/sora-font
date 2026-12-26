"""Build the Windows Office proof kit from two reviewed Sora distributions."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LAUNCH = r"""@echo off
setlocal
cd /d "%~dp0"
echo Sora 2.100 - Windows Office proof
echo Save your work and close Word and PowerPoint before continuing.
echo This test temporarily loads 20 fonts and creates local proof files.
pause
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -STA -File "%~dp0Test-Sora.ps1"
set "result=%errorlevel%"
if not "%result%"=="0" echo The test needs review. Please keep any result ZIP or error message.
pause
exit /b %result%
"""


def crlf(text):
    return text.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8")


def runner():
    # Reuse the source for the legacy Word and PowerPoint COM calls exactly.
    reference = (HERE.parents[1] / "check_office_windows.ps1").read_text(encoding="utf-8-sig")
    start = reference.index("function Assert-OfficeIdle")
    end = reference.index("\nif ($env:OS", start)
    helpers = reference[start:end]
    for name in ("Get-ProofCases", "New-WordProof", "New-PowerPointProof"):
        if f"function {name} " not in helpers:
            raise ValueError(f"Missing shared proof function {name}")
    header = "#requires -Version 5.1\nSet-StrictMode -Version Latest\n$ErrorActionPreference = 'Stop'\n"
    # Desktop PowerShell reads BOM-less files in the Windows ANSI code page.
    return b"\xef\xbb\xbf" + crlf(header + helpers + "\n" + (HERE / "session.ps1").read_text(encoding="utf-8"))


def build(office, fonts, output):
    payload = {"Run.cmd": crlf(LAUNCH), "Test-Sora.ps1": runner(),
               "README.txt": crlf((HERE / "README.txt").read_text(encoding="utf-8"))}
    with ZipFile(office) as kit:
        for name in ("OFL.txt", "AUTHORS.txt", "FONTLOG.txt"):
            payload[name] = kit.read(name)
        for style in ("Regular", "Italic", "Bold", "BoldItalic"):
            for weight in ("Thin", "ExtraLight", "Light", "Medium"):
                path = f"Sora {weight} Office/Sora{weight}Office-{style}.ttf"
                payload["Office/" + path] = kit.read(path)
            path = "ttf/Sora-" + style + ".ttf"
            payload["fonts/" + path] = (fonts / path).read_bytes()
    for path, data in payload.items():
        if not path.endswith(".ttf"):
            continue
        with TTFont(BytesIO(data), lazy=True) as face:
            cps = face.getBestCmap()
            expected = 4349 if path.startswith("fonts/") else 587
            if len(cps) != expected or not set(map(ord, "ӘҒҘҠҢӨҪҮҺ₺₽₸₮₴₹₩₿")) <= set(cps):
                raise ValueError(f"Invalid coverage in {path}")
            if face["name"].getDebugName(6) != Path(path).stem:
                raise ValueError(f"Unexpected font name in {path}")
    payload["SHA256SUMS"] = "".join(
        f"{sha256(data).hexdigest()}  {name}\n" for name, data in sorted(payload.items())
    ).encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output, "w", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for name, data in sorted(payload.items()):
            archive.writestr(name, data)
    with ZipFile(output) as archive:
        if archive.testzip() or set(archive.namelist()) != payload.keys():
            raise ValueError("Invalid kit")
    print(sha256(output.read_bytes()).hexdigest(), output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--office", type=Path, default=ROOT / "dist/Sora-GoogleFonts-Review/Sora-2.100-Office.zip")
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist/Sora-Windows-Office-Test.zip")
    args = parser.parse_args()
    build(args.office, args.fonts, args.output)
