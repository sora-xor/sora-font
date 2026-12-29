"""Compare independently verified DirectWrite runs on ARM64 and x64."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path


def read_raw(folder, name):
    if name in ("run.tsv", "proof.bin"):
        return gzip.decompress((folder / (name + ".gz")).read_bytes())
    return (folder / name).read_bytes()


def compare(arm64, x64):
    """Require exact agreement on inputs, shaping, widths and captured masks."""
    machines = ("ARM64", "AMD64")
    reports = []
    for folder, machine in zip((arm64, x64), machines, strict=True):
        report = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        boot = (folder / "boot.txt").read_text(encoding="ascii")
        lines = [line.strip() for line in boot.splitlines() if line.strip()]
        if (machine not in lines or report.pop("windows") != lines
                or lines[-3:] != ["coverage 0", "regular 0", "italic 0"]):
            raise ValueError(f"Unexpected Windows log for {machine}")
        reports.append(report)
    if reports[0] != reports[1]:
        raise ValueError("Windows summaries differ beyond machine identification")
    report = reports[0]
    files = ["samples.tsv", "fonts.sha256", "regular.tsv", "italic.tsv", "engine.txt",
             "run.tsv", "proof.bin", "Italic-800.png", "Upright-400.png"]
    if "optional" in report:
        files.extend(["Optional.png", "Endings.png", "EndingWidths.tsv"])
    digests = {}
    for name in files:
        raw = read_raw(arm64, name)
        if raw != read_raw(x64, name):
            raise ValueError(f"ARM64 and x64 differ in {name}")
        digest = sha256(raw).hexdigest()
        if name in report["sha256"] and digest != report["sha256"][name]:
            raise ValueError(f"Recorded hash differs for {name}")
        digests[name] = digest
    return {"architectures": machines, "runs_per_architecture": report["runs"],
            "captures_per_architecture": report["captures"], "identical_raw_sha256": digests}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm64", type=Path, help="Verified ARM64 evidence")
    parser.add_argument("x64", type=Path, help="Verified x64 evidence")
    args = parser.parse_args()
    print(json.dumps(compare(args.arm64, args.x64), indent=2))
