"""Check the NAM proposals in a disposable upstream tree. No font or checker edits."""
import argparse
from importlib.metadata import distribution
import csv
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata

from fontTools.ttLib import TTFont

PATCHES = Path(__file__).resolve().parent
VARIANTS = ("base", "01", "02")
SUBSETS = ("latin", "latin-ext", "cyrillic", "cyrillic-ext")
FILES = ["subsets-input/" + s + "_unique-glyphs.nam" for s in SUBSETS[:2]]
NAMES = ("01-latin-marks-and-text.patch", "02-shared-characters-for-review.patch")
CORE_FILE = distribution("glyphsets").locate_file("glyphsets/results/nam/GF_Latin_Core.nam")
CORE = {int(v,16) for v in re.findall(r"^0x([A-F0-9]+)", CORE_FILE.read_text(), re.M)}


def definitions(tree):
    result = {}
    for f in (tree / "Lib/gfsubsets/data").glob("*_unique-glyphs.nam"):
        values = re.findall(r"^0x([A-F0-9]+)", f.read_text(), re.M)
        result[f.name.split("_unique-glyphs")[0]] = {int(v,16) for v in values}
    return result


def label(c):
    return f"U+{c:04X}"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tree", type=Path, help="Unpatched googlefonts/nam-files source tree")
    p.add_argument("family", type=Path, help="Folder containing the two full Sora core TTFs")
    p.add_argument("--output", type=Path, default=Path.cwd())
    args = p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    cmaps = []
    for path in sorted(args.family.glob("*.ttf")):
        print(path.name, sha256(path.read_bytes()).hexdigest())
        with TTFont(path, lazy=True) as font:
            cmaps.append(set(font.getBestCmap()))
    assert len(cmaps)==2 and cmaps[0]==cmaps[1]
    cmap = cmaps[0]
    print("Code points in each reference file",len(cmap))
    assert CORE <= cmap
    additions = {}
    initial_errors = {}
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)/"nam-files"
        shutil.copytree(args.tree,tree,ignore=shutil.ignore_patterns(".git","__pycache__","target"))
        subprocess.run(["git","init","--quiet"],cwd=tree,check=True)
        env = dict(os.environ,PYTHONDONTWRITEBYTECODE="1")
        for i,stage in enumerate(VARIANTS):
            if i:
                patch = (PATCHES/NAMES[i-1]).resolve()
                for flags in (["--check"],[]):
                    subprocess.run(["git","apply","--whitespace=error",*flags,str(patch)],cwd=tree,check=True)
                print(f"Patch {stage} applies cleanly")
            data = tree/"Lib/gfsubsets/data"
            before = {f:(data/Path(f).name).read_bytes() for f in FILES}
            subprocess.run([sys.executable,"scripts/preprocess_namfile.py",*FILES],cwd=tree,
                           env=env,stdout=subprocess.PIPE,check=True)
            assert all((data/Path(f).name).read_bytes()==b for f,b in before.items()),"generated data differ"
            print(stage,"both generated files reproduced byte for byte")
            sets=definitions(tree)
            if i==0:
                baseline=sets
                previous=sets
            assert sets.keys()==baseline.keys()
            assert all(sets[k]>=previous[k] for k in sets)
            for k in sets:
                added=sets[k]-previous[k]
                if added:
                    assert k in SUBSETS[:2] and added <= cmap
                    assert added.isdisjoint(additions)
                    additions.update({cp:(stage,k)for cp in added})
                    print("Added to",k,", ".join(map(label,sorted(added))))
            previous=sets
            gaps=cmap-set().union(*(sets[k] for k in SUBSETS))
            print(stage,"uncovered",len(gaps),"including Latin Core",len(gaps&CORE))
            print("  "+", ".join(map(label,sorted(gaps))))
            if i==0:
                old_gaps=gaps
            assert gaps == old_gaps-additions.keys()
            assert len(additions)==(0,11,28)[i]
            # Run the actual, unchanged upstream test in an independent interpreter.
            test = subprocess.run([sys.executable,"-c","from test_overlaps import test_overlaps; test_overlaps()"],
                env=dict(env,PYTHONPATH=os.pathsep.join(["Lib","tests"])),cwd=tree,
                capture_output=True,text=True)
            output = test.stdout+test.stderr
            failures=dict(re.findall(r"^Codepoint U\+([A-F0-9]+) is in multiple subsets: (.+)$",output,re.M))
            if test.returncode and (not failures or "AssertionError" not in output):
                raise RuntimeError(output)
            print(stage,"upstream test_overlaps", "FAIL" if test.returncode else "PASS", len(failures),"flagged")
            if i==0:
                initial_errors=failures
            changes={cp for cp in failures if failures[cp]!=initial_errors.get(cp)}
            print("New or expanded reports",", ".join("U+"+cp for cp in sorted(changes)) or "none")
            if i==1:
                assert failures==initial_errors
            (args.output/f"overlaps-{stage}.txt").write_text(test.stdout)
        assert 0xE000 not in additions and not (gaps-{0xE000})
        with (args.output/"codepoints.tsv").open("w") as out:
            rows=csv.writer(out,delimiter="\t",lineterminator="\n")
            rows.writerow(["Code point","Unicode name","GF Latin Core","Proposed stage","Proposed subset","Existing raw memberships"])
            for c in sorted(old_gaps):
                stage,subset=additions.get(c,("excluded","none"))
                rows.writerow([label(c),unicodedata.name(chr(c),"Private-use Sora sign"),"yes" if c in CORE else "no",stage,subset,
                               ", ".join(sorted(k for k in baseline if c in baseline[k])) or "none"])
        print("Both patches are additive. No upstream overlap tests were altered.")
        print("This comparison is not an upstream passing test or evidence of hosted delivery.")


if __name__=="__main__":
    main()
