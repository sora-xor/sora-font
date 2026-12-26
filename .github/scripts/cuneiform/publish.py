"""Stage verified evidence first, then switch names with the checksum list last."""

import os
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

from compare import MANIFEST
from notes import NOTES, QA
from release import SUMS, TABLE, api, current, digests, fetch, release, report_name, tag_commit


def upload(data, path, name):
    url = data["upload_url"].split("{")[0] + "?name=" + quote(name)
    mime = {".zip": "application/zip", ".tsv": "text/tab-separated-values"}
    return api(url, "--input", str(path), "-X", "POST", "-H", "Content-Type: " + mime.get(path.suffix, "text/plain"))


def rename(asset, name):
    api(f"releases/assets/{asset['id']}", "-X", "PATCH", "-f", f"name={name}")


def remove(asset):
    api(f"releases/assets/{asset['id']}", "-X", "DELETE")


def body(data):
    return (data.get("body") or "").replace("\r\n", "\n")


def set_body(data, text):
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / NOTES
        path.write_text(text, encoding="utf-8")
        api(f"releases/{data['id']}", "-X", "PATCH", "-F", f"body=@{path}")


def publish(tag, folder):
    data, assets = current(tag)
    if data.get("immutable"):
        raise ValueError("Cannot update an immutable release")
    names = (report_name(tag), TABLE, MANIFEST, QA, SUMS)
    notes = (folder / NOTES).read_text(encoding="utf-8")
    original = digests(assets)
    expected = original.copy()
    for name in names:
        expected[name] = sha256((folder / name).read_bytes()).hexdigest()
    if MANIFEST in original and original[MANIFEST] != expected[MANIFEST]:
        raise ValueError("The font checksums changed")
    sums = "".join(f"{expected[n]}  {n}\n" for n in sorted(expected) if n != SUMS)
    if (folder / SUMS).read_bytes() != sums.encode():
        raise ValueError("The proposed checksum list does not match the release and verified evidence")

    prefix = f"{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}-"
    staged, previous = {}, {}
    editing_notes = False
    try:
        for name in names:
            if original.get(name) == expected[name]:
                continue
            asset = staged[name] = upload(data, folder / name, "next-" + prefix + name)
            if asset["state"] != "uploaded" or asset["digest"] != "sha256:" + expected[name]:
                raise ValueError(f"Staged upload failed verification: {name}")

        for name, asset in staged.items():
            if name in assets:
                rename(assets[name], "previous-" + prefix + name)
                previous[name] = assets[name]
            rename(asset, name)
        updated, live = release(tag)
        for name, old in previous.items():
            if live.pop("previous-" + prefix + name)["id"] != old["id"]:
                raise ValueError(f"Unexpected previous asset for {name}")
        if (updated["id"] != data["id"] or tag_commit(tag) != os.environ["COMMIT"]
                or digests(live) != expected):
            raise ValueError("Release changed during upload")
        with TemporaryDirectory() as tmp:
            for name in names:
                fetch(live[name], Path(tmp) / name)

        # Check for edits made while the new downloads were being verified.
        latest = api(f"releases/{data['id']}")
        if body(latest) != body(data):
            raise ValueError("Release notes changed during upload")
        if notes != body(data):
            editing_notes = True
            set_body(data, notes)
            if body(api(f"releases/{data['id']}")) != notes:
                raise ValueError("Published release notes do not match the verified preview")
    except Exception:
        # Only remove uploads created by this run. Keep old IDs until all checks pass.
        for name, asset in reversed(staged.items()):
            remove(asset)
            if name in previous:
                rename(previous[name], name)
        # A PATCH can have succeeded even when its response was lost.
        if editing_notes and body(api(f"releases/{data['id']}")) == notes:
            set_body(data, body(data))
        raise

    for old in previous.values():
        remove(old)
    final, assets = release(tag)
    if body(final) != notes or digests(assets) != expected:
        raise ValueError("Final notes or assets do not match the verified results")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(f"Verified [{tag}]({data['html_url']}) release notes, QA and {len(expected)-1} checksums.", file=summary)
        for name in names:
            print(f"- [{name}]({live[name]['browser_download_url']})", file=summary)


if __name__ == "__main__":
    publish(os.environ["TAG"], Path("attachments"))
