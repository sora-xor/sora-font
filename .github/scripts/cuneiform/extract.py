"""Verify a GitHub source archive and stage only cuneiform build inputs."""

import argparse
import json
import platform
import stat
import tarfile
from hashlib import sha1, sha256
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


FONT_SUFFIXES = {".ttf", ".otf", ".woff", ".woff2", ".ttc", ".otc"}


def tree_digest(entries: dict[str, str]) -> str:
    """Hash sorted repository paths and Git blob IDs, independent of archive format."""
    digest = sha256()
    for name, oid in sorted(entries.items()):
        digest.update(name.encode() + b"\0" + oid.encode("ascii") + b"\n")
    return digest.hexdigest()


def build_input(path):
    return (
        str(path) == "requirements.txt"
        or (str(path.parent) == "sources" and path.suffix in {".py", ".sh", ".glyphs"})
        or (str(path.parent) == "sources/extensions" and path.suffix in {".py", ".txt"})
    )


def members(archive, commit):
    """Yield regular files and directories only. Never extract member paths directly."""
    if archive.suffix == ".zip":
        with ZipFile(archive) as z:
            if z.comment != commit.encode():
                raise ValueError("ZIP commit mismatch")
            for item in z.infolist():
                kind = stat.S_IFMT(item.external_attr >> 16)
                if kind not in (0, stat.S_IFDIR if item.is_dir() else stat.S_IFREG):
                    raise ValueError(f"Unsupported ZIP member: {item.filename}")
                yield item.orig_filename, None if item.is_dir() else z.read(item)
    else:
        with tarfile.open(archive, "r:gz") as tar:
            if tar.pax_headers.get("comment") != commit:
                raise ValueError("Tarball commit mismatch")
            for item in tar:
                if not (item.isfile() or item.isdir()):
                    raise ValueError(f"Unsupported tar member: {item.name}")
                yield item.name, None if item.isdir() else tar.extractfile(item).read()


def extract(ext, commit, expected_tree):
    for directory in ("source", "report", "out", "release"):
        path = Path(directory)
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Expected a clean workspace, found {path}")

    archive = Path("source." + ext)
    if archive.is_symlink() or not archive.is_file():
        raise ValueError(f"Expected a regular file: {archive}")

    entries, selected, seen = {}, {}, set()
    excluded = 0
    prefix = None
    for name, data in members(archive, commit):
        parts = name.removesuffix("/").split("/")
        if any(p in ("", ".", "..") for p in parts) or "\\" in name or "\0" in name:
            raise ValueError(f"Invalid archive path: {name!r}")
        prefix = prefix or parts[0]
        if parts[0] != prefix or (len(parts) == 1 and data is not None):
            raise ValueError(f"Expected a single archive root: {name}")
        path = PurePosixPath(*parts[1:])
        if path in seen:
            raise ValueError(f"Duplicate archive path: {name}")
        seen.add(path)
        if data is None:
            continue

        entries[str(path)] = sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if path.suffix.lower() in FONT_SUFFIXES:
            excluded += 1
        elif build_input(path):
            selected[path] = data

    tree = tree_digest(entries)
    if tree != expected_tree:
        raise ValueError(f"Source tree mismatch: expected {expected_tree}, found {tree}")

    # Only write after every member has passed the tree check.
    Path("source").mkdir()
    report = Path("report")
    report.mkdir()
    hashes = []
    for path, data in sorted(selected.items()):
        dest = Path("source") / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)
        hashes.append(f"{sha256(data).hexdigest()}  {path}\n")

    metadata = {
        "os": platform.system(), "machine": platform.machine(), "platform": platform.platform(),
        "python": platform.python_version(), "archive": ext, "commit": commit, "tree": tree,
        "archive_sha256": sha256(archive.read_bytes()).hexdigest(), "files": len(entries),
        "excluded_fonts": excluded, "build_inputs": len(selected),
    }
    text = json.dumps(metadata, indent=2)
    (report / "environment.json").write_text(text + "\n", encoding="utf-8")
    (report / "inputs.sha256").write_text("".join(hashes), encoding="utf-8")
    archive.unlink()
    print(text)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("format", choices=("zip", "tar.gz"))
    parser.add_argument("commit")
    parser.add_argument("tree_digest")
    args = parser.parse_args()
    extract(args.format, args.commit, args.tree_digest)
