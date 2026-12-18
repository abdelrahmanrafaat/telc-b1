"""Check that folder transfers preserve every generated file, including hidden files."""

import hashlib
from pathlib import Path
import tempfile
import unittest

from build_phone_site import MARKER
from check_phone_site import check_output_hashes


class BuildIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.output = Path(self.temp.name)
        files = {"index.html": b'<p>Study</p>', MARKER: b'Generated site\n'}
        for name, data in files.items():
            (self.output / name).write_bytes(data)
        self.hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}

    def test_complete_folder_is_accepted(self):
        self.assertEqual(check_output_hashes(self.output, self.hashes), sorted(self.hashes))

    def test_missing_hidden_marker_is_rejected(self):
        (self.output / MARKER).unlink()
        with self.assertRaisesRegex(AssertionError, "file list changed"):
            check_output_hashes(self.output, self.hashes)

    def test_same_size_html_corruption_is_rejected(self):
        (self.output / "index.html").write_bytes(b'<p>Tests</p>')
        with self.assertRaisesRegex(AssertionError, "Build output changed: index.html"):
            check_output_hashes(self.output, self.hashes)

    def test_unexpected_file_is_rejected(self):
        (self.output / "unexpected.txt").write_text("not in the checked build")
        with self.assertRaisesRegex(AssertionError, "file list changed"):
            check_output_hashes(self.output, self.hashes)


if __name__ == "__main__":
    unittest.main()
