"""Exercise clean extraction without network access or a repository checkout."""

import io
import json
import os
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from hashlib import sha1, sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from extract import extract, tree_digest


COMMIT = "a" * 40
FILES = {
    "requirements.txt": b"dependency", "sources/build.sh": b"build",
    "sources/sora.glyphs": b"design", "sources/extensions/signs.txt": b"signs",
    "sources/core/old.TTF": b"prebuilt", "docs/fonts/demo.woff2": b"webfont",
    "README.md": b"readme",
}


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        self.tree = tree_digest({
            name: sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            for name, data in FILES.items()
        })

    def build_zip(self):
        with ZipFile("source.zip", "w") as z:
            z.comment = COMMIT.encode()
            for name, data in FILES.items():
                z.writestr("repo/" + name, data)

    def check_inputs(self, ext):
        Path(".git").mkdir()
        with redirect_stdout(io.StringIO()):
            extract(ext, COMMIT, self.tree)
        expected = {name: data for name, data in FILES.items() if data in
                    (b"build", b"dependency", b"design", b"signs")}
        root = Path("source")
        self.assertEqual({str(f.relative_to(root)): f.read_bytes()
                          for f in root.rglob("*") if f.is_file()}, expected)
        metadata = json.loads(Path("report/environment.json").read_text())
        self.assertEqual((metadata["files"], metadata["excluded_fonts"], metadata["build_inputs"]),
                         (len(FILES), 2, len(expected)))
        self.assertEqual(Path("report/inputs.sha256").read_text().splitlines(), [
            f"{sha256(data).hexdigest()}  {name}" for name, data in sorted(expected.items())
        ])

    def test_zip(self):
        self.build_zip()
        self.check_inputs("zip")

    def test_tar(self):
        with tarfile.open("source.tar.gz", "w:gz", pax_headers={"comment": COMMIT}) as tar:
            for name, data in FILES.items():
                entry = tarfile.TarInfo("repo/" + name)
                entry.size = len(data)
                tar.addfile(entry, io.BytesIO(data))
        self.check_inputs("tar.gz")

    def test_commit_and_entire_tree_required(self):
        self.build_zip()
        with self.assertRaisesRegex(ValueError, "commit mismatch"):
            extract("zip", "b" * 40, self.tree)
        with ZipFile("source.zip", "a") as z:
            z.writestr("repo/docs/extra", "not a build input")
        with self.assertRaisesRegex(ValueError, "tree mismatch"):
            extract("zip", COMMIT, self.tree)
        self.assertFalse(Path("source").exists())

    def test_invalid_members(self):
        link = ZipInfo("repo/sources/link.py")
        link.external_attr = 0o120777 << 16
        for name in ("repo/../outside", "/repo/absolute", "repo/a/./b", "other/x", link):
            with self.subTest(name=name):
                self.build_zip()
                with ZipFile("source.zip", "a") as z:
                    z.writestr(name, "outside")
                with self.assertRaisesRegex(ValueError, "Invalid|single|Unsupported"):
                    extract("zip", COMMIT, self.tree)
                self.assertFalse(Path("source").exists())

    def test_duplicate_and_link_in_tar(self):
        for kind, error in ((tarfile.REGTYPE, "Duplicate"), (tarfile.SYMTYPE, "Unsupported")):
            with self.subTest(kind=kind):
                with tarfile.open("source.tar.gz", "w:gz", pax_headers={"comment": COMMIT}) as tar:
                    entry = tarfile.TarInfo("repo/sources/build.py")
                    tar.addfile(entry)
                    entry.type = kind
                    tar.addfile(entry)
                with self.assertRaisesRegex(ValueError, error):
                    extract("tar.gz", COMMIT, self.tree)

    def test_rejects_previous_inputs_and_outputs(self):
        self.build_zip()
        for name in ("source", "report", "out", "release"):
            with self.subTest(name=name), self.assertRaises(FileExistsError):
                Path(name).mkdir()
                try:
                    extract("zip", COMMIT, self.tree)
                finally:
                    Path(name).rmdir()
