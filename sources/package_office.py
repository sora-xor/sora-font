"""Build the 16-style Windows Office kit from Sora Multilingual TTFs."""

import argparse
from pathlib import Path

from package import ROOT, package_office


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fonts", type=Path, default=ROOT / "fonts")
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    package_office(args.fonts, args.output, multilingual=True)
