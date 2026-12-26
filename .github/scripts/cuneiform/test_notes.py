"""Check release documentation migration and checksum updates offline."""

import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import MANIFEST
from notes import END, HEADING, NOTES, QA, START, replace_section, write_documents
from release import PACKAGES, SUMS, TABLE, report_name

TAG = "cuneiform-v2.100"
REPO = "https://github.com/sora-xor/sora-font"
OLD = f"[Four clean builds]({REPO}/actions/runs/123)"


class NotesTests(unittest.TestCase):
    def test_migrate_legacy_qa_and_release_notes(self):
        block = f"{START}\nNew verification\n{END}"
        qa = (f"# QA\n\n{OLD} tested both GitHub source archives on Linux and macOS. "
              f"The [per-font table]({REPO}/releases/download/{TAG}/font-comparison.tsv) lists hashes.\n\n"
              "## Release checks\n\nUse checksums to verify the 12 accompanying downloads in one folder.\n\n"
              f"```text\n{'a' * 64}  Sora-Cuneiform.zip\n{'b' * 64}  font-comparison.tsv\n```\n")
        self.assertEqual(replace_section(qa, "New verification", qa=True),
                         "# QA\n\n## Release checks\n\nUse checksums to verify all accompanying downloads "
                         f"in one folder.\n\n{block}\n")
        body = (f"Overview\n\n## Clean rebuild verification\n\n{OLD} reproduced all 52 fonts.\n\n"
                "[Results](font-comparison.tsv)\n\n## Downloads\n\nFull family\n")
        self.assertEqual(replace_section(body.replace("\n", "\r\n"), "New verification", qa=False),
                         f"Overview\n\n{block}\n\n## Downloads\n\nFull family\n")

    def test_first_run_and_updated_report(self):
        output = Path(self.enterContext(TemporaryDirectory()))
        info = dict(tag=TAG, release=f"{REPO}/releases/tag/{TAG}", commit="a" * 40,
                    github_run=f"{REPO}/actions/runs/456",
                    builds=[dict(source=dict(machine=arch), job=f"job/{i}")
                            for i, arch in enumerate(("x86_64", "x86_64", "arm64", "arm64"))])
        report = report_name(TAG)
        hashes = {n: sha256(n.encode()).hexdigest() for n in (*PACKAGES, TABLE, MANIFEST, report, "reader.pdf")}
        write_documents(info, hashes, "Overview", "", output)
        body = (output / NOTES).read_text()
        qa = (output / QA).read_text()
        self.assertTrue(qa.startswith("# Sora Cuneiform 2.100 QA\n"))
        self.assertIn("208 byte comparisons passed", body)
        previous = hashes.copy()
        hashes[report] = "b" * 64
        info["github_run"] = f"{REPO}/actions/runs/789"
        for build in info["builds"]:
            build["job"] = info["github_run"] + "/" + build["job"]
        write_documents(info, hashes, body + "\nManual note\n", qa + "\nLimitations\n", output)
        body = (output / NOTES).read_text()
        qa = (output / QA).read_text()
        self.assertTrue(body.startswith("Overview\n"))
        self.assertTrue(body.endswith("\nManual note\n"))
        self.assertTrue(qa.endswith("\nLimitations\n"))
        for text in (body, qa):
            self.assertEqual(text.count(HEADING), 1)
            self.assertNotIn("runs/456", text)
            self.assertIn("runs/789", text)
            for build in info["builds"]:
                self.assertIn(build["job"], text)
            self.assertIn(f"{hashes[report]}  {report}", text)
        for name in (report, QA, SUMS):
            self.assertNotIn(previous[name], body + qa)
            self.assertIn(f"{hashes[name]}  {name}", body)
        for name in (QA, SUMS):
            digest = sha256((output / name).read_bytes()).hexdigest()
            self.assertEqual(hashes[name], digest)
            self.assertNotIn(digest, qa)
        self.assertEqual((output / SUMS).read_text(),
                         "".join(f"{hashes[n]}  {n}\n" for n in sorted(hashes) if n != SUMS))

    def test_refuse_damaged_or_ambiguous_sections(self):
        for text in (START, END, END + START, START * 2 + END, START + END * 2):
            with self.subTest(text=text), self.assertRaises(ValueError):
                replace_section(text, "new", qa=True)
        with self.assertRaises(ValueError):
            replace_section(f"{HEADING}\n\nManual content", "new", qa=False)
