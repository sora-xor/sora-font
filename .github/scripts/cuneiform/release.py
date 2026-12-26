"""Pin the GitHub release, tagged tree and download hashes for all jobs."""

import hashlib
import json
import os
import re
import subprocess
import time
from pathlib import Path

from extract import tree_digest

PACKAGES = ("Sora-Cuneiform.zip", "Sora-Cuneiform-Variable.zip")
SUMS = "Sora-Cuneiform-SHA256SUMS"
TABLE = "font-comparison.tsv"


def report_name(tag):
    if not re.fullmatch(r"cuneiform-v[0-9]+(?:\.[0-9]+)+(?:-[A-Za-z0-9][A-Za-z0-9.-]*)?", tag):
        raise ValueError(f"Expected a cuneiform release version, got {tag!r}")
    return f"Sora-Cuneiform-{tag.removeprefix('cuneiform-v')}-verification.zip"


def api(endpoint, *args):
    repo = os.environ["GITHUB_REPOSITORY"]
    url = endpoint if endpoint.startswith("https://") else f"repos/{repo}/{endpoint}"
    data = subprocess.check_output(["gh", "api", url, *args], timeout=120)
    return json.loads(data) if data else None


def tag_commit(tag):
    return api(f"commits/refs/tags/{tag}")["sha"]


def release(tag, wait=False):
    report_name(tag)
    # A publisher can attach the two font packages shortly after publishing.
    for attempt in range(13 if wait else 1):
        if attempt:
            time.sleep(15)
        data = api(f"releases/tags/{tag}")
        if data["tag_name"] != tag or data["draft"]:
            raise ValueError("Expected a published release for the requested tag")
        assets = {a["name"]: a for a in data["assets"]}
        if all(n in assets for n in PACKAGES) and all(a["state"] == "uploaded" for a in assets.values()):
            return data, assets
    raise ValueError(f"Finish uploading both {PACKAGES} and all other assets before verification")


def digests(assets):
    result = {}
    for name, asset in assets.items():
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]*", name):
            raise ValueError(f"Unsupported release filename: {name!r}")
        digest = asset.get("digest") or ""
        if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
            raise ValueError(f"Missing GitHub SHA-256 for {name}")
        result[name] = digest[7:]
    return result


def inventory(assets, body=""):
    for name in assets:
        if re.match(r"(?:next|previous)-[0-9]+-", name):
            raise ValueError(f"Resolve leftover temporary release asset before retrying: {name}")
    return hashlib.sha256(json.dumps([digests(assets), body or ""], sort_keys=True).encode()).hexdigest()


def current(tag):
    data, assets = release(tag)
    if (str(data["id"]) != os.environ["RELEASE_ID"] or tag_commit(tag) != os.environ["COMMIT"]
            or inventory(assets, data.get("body")) != os.environ["INVENTORY"]):
        raise ValueError("Release notes, tag or assets changed during verification. Start a new run.")
    return data, assets


def fetch(asset, dest):
    subprocess.run(["curl", "-fsSL", "--retry", "4", "--max-time", "180", "-o", str(dest),
                    asset["browser_download_url"]], check=True)
    if "sha256:" + hashlib.sha256(dest.read_bytes()).hexdigest() != asset["digest"]:
        raise ValueError(f"Download does not match GitHub's SHA-256 for {dest.name}")


def check_sums(sums, hashes):
    # The packaging script covers four files. A rerun may already cover every asset.
    seen = set()
    for line in sums.splitlines():
        value, _, name = line.partition("  ")
        if name in seen or hashes.get(name) != value or name == SUMS:
            raise ValueError(f"Inconsistent release checksum for {name!r}")
        seen.add(name)
    if not seen.issuperset(PACKAGES):
        raise ValueError("Existing release checksums must cover both ZIPs")


def prepare(tag):
    data, assets = release(tag, wait=True)
    commit = tag_commit(tag)
    if os.environ["GITHUB_EVENT_NAME"] == "release":
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["release"]
        if data["id"] != event["id"] or commit != os.environ["GITHUB_SHA"]:
            raise ValueError("Release or tagged commit changed since publication")
    tree = api(f"git/trees/{commit}?recursive=1")
    if tree["truncated"] or any(f["type"] not in {"blob", "tree"} for f in tree["tree"]):
        raise ValueError("Cannot verify an incomplete tree or a tree with submodules")
    entries = {f["path"]: f["sha"] for f in tree["tree"] if f["type"] == "blob"}
    print(f"Verifying {tag} at {commit} against {len(entries)} Git blobs")
    with open(os.environ["GITHUB_OUTPUT"], "a") as out:
        print(f"commit={commit}\ntree={tree_digest(entries)}", file=out)
        print(f"id={data['id']}\ninventory={inventory(assets, data.get('body'))}", file=out)


if __name__ == "__main__":
    prepare(os.environ["TAG"])
