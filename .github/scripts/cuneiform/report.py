"""Verify the four runner artifacts and assemble the public evidence."""

import json
import os
import re
import shutil
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from compare import FONTS, LABELS, MANIFEST, compare
from notes import QA, write_documents
from release import PACKAGES, SUMS, TABLE, api, check_sums, current, digests, fetch, report_name


def collect(builds, report, commit, tree, run):
    jobs = {j["name"]: j for j in api(f"actions/runs/{run}/jobs")["jobs"]}
    artifacts = {a["name"]: a for a in api(f"actions/runs/{run}/artifacts")["artifacts"]}
    results = []
    inputs = (builds / LABELS[0] / "report/inputs.sha256").read_bytes()
    for label in LABELS:
        job, artifact = jobs[label], artifacts[label]
        src = builds / label / "report"
        meta = json.loads((src / "environment.json").read_text())
        host, ext = label.split("-", 1)
        system = {"Linux": "Linux", "macOS": "Darwin"}[host]
        runner = {"Linux": "ubuntu-latest", "macOS": "macos-latest"}[host]
        if (runner not in job["labels"] or artifact["expired"]
                or not re.fullmatch("sha256:[a-f0-9]{64}", artifact["digest"])):
            raise ValueError(f"Invalid runner or artifact for {label}")
        if (job["conclusion"] != "success" or meta["os"] != system or meta["archive"] != ext
                or meta["commit"] != commit or meta["tree"] != tree or not inputs
                or (src / "inputs.sha256").read_bytes() != inputs):
            raise ValueError(f"Runner or source mismatch in {label}")
        for name in ("environment.json", "inputs.sha256", "packages.txt"):
            shutil.copyfile(src / name, report / label / name)
        results.append(dict(source=meta, job=job["html_url"], runner=job["runner_name"],
                            started_utc=job["started_at"], finished_utc=job["completed_at"],
                            artifact_sha256=artifact["digest"].removeprefix("sha256:"), matched=len(FONTS)))
    return results


def readme(info):
    tag, builds = info["tag"], info["builds"]
    repo = info["release"].split("/releases/")[0]
    count = len(FONTS)
    total = len(builds) * count
    rows = []
    for label, build in zip(LABELS, builds, strict=True):
        host, ext = label.split("-", 1)
        meta = build["source"]
        rows.append(f"| {host} {meta['machine']} | {ext} | {meta['python']} | [{count}/{count}]({build['job']}) |")
    first = builds[0]["source"]
    return f"""# Sora Cuneiform {tag.removeprefix('cuneiform-v')} clean rebuild verification

**{total}/{total} byte comparisons passed.** All four builds reproduced the {count} published fonts
(18 TTF, 16 OTF and 18 WOFF2). Both variable TTFs also match the separate desktop package.

| Host | Source | Python | Matched |
| --- | --- | --- | --- |
{chr(10).join(rows)}

[Release]({info['release']}) · [Tagged commit]({repo}/commit/{info['commit']}) · [Verification run]({info['github_run']})

Each runner checked {first['files']:,} files in the GitHub [ZIP]({repo}/archive/refs/tags/{tag}.zip)
or [tar.gz]({repo}/archive/refs/tags/{tag}.tar.gz) against the tagged Git tree. It selected
{first['build_inputs']} build inputs, excluded {first['excluded_fonts']} precompiled fonts and
installed the archived dependencies in a fresh environment. Regression, sanitizer, coverage,
shaping and outline checks passed.

A separate job checked every rebuilt font directly against the published bytes and SHA-256.
The comparison covers the font files. ZIP containers and specimens can vary.

[Individual SHA-256 comparisons](font-comparison.tsv) · [Font checksums]({MANIFEST}) · [Build details and release input hashes](builds.json)
"""


def main():
    tag, commit, run = (os.environ[k] for k in ("TAG", "COMMIT", "GITHUB_RUN_ID"))
    data, assets = current(tag)
    hashes = digests(assets)
    release, builds, report, output = map(Path, ("release", "builds", "report", "attachments"))
    release.mkdir()
    report.mkdir()
    for name in (*PACKAGES, MANIFEST, SUMS):
        if name in assets:
            fetch(assets[name], release / name)
    if SUMS in assets:
        check_sums((release / SUMS).read_text(), hashes)

    # QA is editable release documentation, separate from the archived build inputs.
    qa_text = ""
    if QA in assets:
        fetch(assets[QA], release / QA)
        qa_text = (release / QA).read_text(encoding="utf-8")

    compare(release, builds, report)
    results = collect(builds, report, commit, os.environ["TREE"], run)
    info = dict(github_run=f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{run}",
                release=data["html_url"], tag=tag, commit=commit,
                reference_hashes={f.name: hashes[f.name] for f in sorted(release.iterdir()) if f.name != QA},
                builds=results)
    (report / "builds.json").write_text(json.dumps(info, indent=2) + "\n")
    (report / "README.md").write_text(readme(info))
    workflow = Path(__file__).resolve().parents[2] / "workflows/cuneiform-reproducibility.yml"
    shutil.copyfile(workflow, report / "verification-workflow.yml")

    output.mkdir()
    with ZipFile(output / report_name(tag), "w", compression=ZIP_DEFLATED) as z:
        for path in sorted(report.rglob("*")):
            if path.is_file():
                z.write(path, path.relative_to(report))
    for name in (TABLE, MANIFEST):
        shutil.copyfile(report / name, output / name)
    for path in output.iterdir():
        hashes[path.name] = sha256(path.read_bytes()).hexdigest()
    write_documents(info, hashes, data.get("body") or "", qa_text, output)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(readme(info).split("[Individual SHA-256", 1)[0], file=summary)
        print("The verified-release artifact includes the report, comparison table, checksums, QA and release notes preview.", file=summary)


if __name__ == "__main__":
    main()
