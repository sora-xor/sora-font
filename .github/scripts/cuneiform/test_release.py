"""Exercise first publication, reruns and failures without writing to GitHub."""

import os
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

import publish
import release
from compare import MANIFEST
from release import PACKAGES, SUMS, TABLE, check_sums, digests, inventory, report_name

TAG = "cuneiform-v3.004"
REPORT = report_name(TAG)


class PublicationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.assets = {}
        self.serial = 0
        for name in (*PACKAGES, "specimen.html", SUMS):
            self.upload(name, b"original")
        self.data = {"id": 17, "tag_name": TAG, "draft": False, "html_url": "release",
                     "upload_url": "https://uploads.github.com/assets{?name,label}"}
        self.enterContext(patch.dict(os.environ, {
            "RELEASE_ID": "17", "COMMIT": "a" * 40, "GITHUB_RUN_ID": "19",
            "GITHUB_RUN_ATTEMPT": "1", "INVENTORY": inventory(self.assets),
            "GITHUB_STEP_SUMMARY": str(self.folder / "summary"),
        }))
        self.enterContext(patch.object(release, "api", self.api))
        self.enterContext(patch.object(publish, "api", self.api))
        self.fetch = self.enterContext(patch.object(publish, "fetch"))
        hashes = digests(self.assets)
        for name in (REPORT, TABLE, MANIFEST):
            (self.folder / name).write_text(name)
            hashes[name] = sha256(name.encode()).hexdigest()
        self.sums = "".join(f"{hashes[n]}  {n}\n" for n in sorted(hashes) if n != SUMS)
        (self.folder / SUMS).write_text(self.sums)

    def upload(self, name, body):
        self.assertNotIn(name, self.assets)
        self.serial += 1
        self.assets[name] = dict(id=self.serial, name=name, state="uploaded",
                                 browser_download_url=name, digest="sha256:" + sha256(body).hexdigest())
        return self.assets[name]

    def api(self, url, *args):
        if url == f"commits/refs/tags/{TAG}":
            return {"sha": "a" * 40}
        if url == f"releases/tags/{TAG}":
            return {**self.data, "assets": list(self.assets.values())}
        if url.startswith("https://uploads.github.com/assets?name="):
            self.assertEqual(args[0], "--input")
            return self.upload(url.split("=")[1], Path(args[1]).read_bytes())
        old = next(n for n, a in self.assets.items() if url == f"releases/assets/{a['id']}")
        if args == ("-X", "DELETE"):
            del self.assets[old]
            return
        self.assertEqual(args[:3], ("-X", "PATCH", "-f"))
        name = args[-1].removeprefix("name=")
        self.assertNotIn(name, self.assets)
        self.assets[name] = {**self.assets.pop(old), "name": name}

    def test_first_publication_and_idempotent_retry(self):
        publish.publish(TAG, self.folder)
        self.assertEqual(set(self.assets), {*PACKAGES, "specimen.html", SUMS, REPORT, TABLE, MANIFEST})
        check_sums(self.sums, digests(self.assets))
        os.environ["INVENTORY"] = inventory(self.assets)
        previous = self.assets.copy()
        publish.publish(TAG, self.folder)
        self.assertEqual(previous, self.assets)

    def test_failed_download_restores_original_ids_and_names(self):
        previous = self.assets.copy()
        self.fetch.side_effect = OSError
        with self.assertRaises(OSError):
            publish.publish(TAG, self.folder)
        self.assertEqual(previous, self.assets)

    def test_release_changed(self):
        self.upload("extra.html", b"added")
        with self.assertRaisesRegex(ValueError, "changed"):
            publish.publish(TAG, self.folder)
        self.assertNotIn(REPORT, self.assets)

    def test_leftover_upload_is_not_included_in_checksums(self):
        self.upload("previous-888-1-" + SUMS, b"interrupted")
        with self.assertRaisesRegex(ValueError, "temporary release asset"):
            inventory(self.assets)

    def test_wrong_checksums(self):
        (self.folder / SUMS).write_text(self.sums.replace("specimen.html", "missing.html"))
        with self.assertRaisesRegex(ValueError, "checksum list"):
            publish.publish(TAG, self.folder)
        self.assertNotIn(REPORT, self.assets)

    def test_reject_bad_tag_and_stale_inputs(self):
        for tag in ("jp-v2.100", "cuneiform-v", "cuneiform-v2.100/other"):
            with self.assertRaises(ValueError):
                report_name(tag)
        with self.assertRaises(ValueError):
            check_sums("0" * 64 + "  Sora-Cuneiform.zip\n", digests(self.assets))
