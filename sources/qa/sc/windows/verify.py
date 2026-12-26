"""Validate one Sora SC 2.100 Windows results directory without installing fonts."""
import argparse
from hashlib import sha256
from pathlib import Path
import re

FONTS = {
    r"Desktop\SoraSC[wght].ttf": "0f64a40304d4cdbabd1e892d01a68372b2a63e86ea27ed2a74148bd22716ac27",
    r"Desktop\SoraSC-Italic[wght].ttf": "558713ed87cf4e450d444c0c977e42ec627cfb14dcb0fa889905c120dbb19a82",
}
PROBES = {
    "ARM64": ("sc-aarch64.exe", "01aec0efc97586b2d015fd2fc7fb9e9bf23fba6e42ba6098a5b21e3b9a446ae4"),
    "x64": ("sc-x86_64.exe", "289dbb46d917b7d69b02adf493ef87926d572d67d3022378103d352e3940379b"),
}
SUCCESS = "PASS 16 faces, 736 sample rasters, 11 Pinyin normalization pairs and 5 nasal marks per face"


def validate(text, done):
    """Check the entire run. This validates log consistency, not its provenance."""
    if done.strip() != "PASS 0" or "FAIL" in text or "DWriteCore" in text:
        raise ValueError("The Windows launcher did not complete successfully")
    host = re.search(r"^Native Windows (ARM64|x64) NT (10\.0\.(\d+)) \| MiniNT key absent$", text, re.M)
    if not host or int(host[3]) < 17763:
        raise ValueError("Missing full Windows version or architecture")
    version = re.search(r"^System32\\dwrite\.dll (\d+\.\d+\.\d+\.\d+)$", text, re.M)
    if not version or not re.search(r"^[a-f0-9]{64}  System32\\dwrite\.dll$", text, re.M):
        raise ValueError("Missing Windows DirectWrite version or hash")
    probe, digest = PROBES[host[1]]
    for name, expected in {probe: digest, **FONTS}.items():
        if text.splitlines().count(f"{expected}  {name}") != 1:
            raise ValueError(f"Incorrect or missing digest for {name}")
    _, sep, run = text.partition(f"> {probe} Desktop\n")
    rows = [line for line in run.splitlines() if line]
    if (not sep or len(rows) != 20 or rows[0] != "Checking Sora SC with system DirectWrite"
            or rows[-3:] != [SUCCESS, "DirectWrite test exit code 0 (0x00000000)", "Launcher PASS 0"]):
        raise ValueError("Truncated or unexpected DirectWrite output")
    for section, style in enumerate(("Upright", "Italic")):
        previous = 0
        for i in range(1, 9):
            prefix = f"{100*i} {style} " + ("34184 Han rasterized " if i == 4 else "")
            row = rows[8*section+i]
            ink = re.fullmatch(prefix + r"PASS Pinyin NFC/NFD, (\d+) ink pixels \((\d+) rare\)", row)
            if not ink or not (previous < int(ink[1]) and 0 < int(ink[2]) <= int(ink[1])):
                raise ValueError(f"Unexpected result for {style} {100*i}")
            previous = int(ink[1])
    return host[1], host[2], version[1]


def verify(folder):
    result = folder / "RESULT.TXT"
    arch, os_build, dw = validate(result.read_text(encoding="ascii", errors="replace"),
                                  (folder / "DONE.TXT").read_text(encoding="ascii"))
    print(f"Verified {arch} Windows NT {os_build}, system DirectWrite {dw}")
    print(SUCCESS)
    print("34,184 Han rasterized at Regular in each style")
    print("Report SHA-256", sha256(result.read_bytes()).hexdigest())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    try:
        verify(args.results)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
