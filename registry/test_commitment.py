import tempfile
import unittest
from pathlib import Path

from commitment import commitment


class CommitmentTest(unittest.TestCase):
    def test_known_sha256_and_changed_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            record = Path(folder) / "review.json"
            record.write_bytes(b"abc")
            first = commitment(record)
            self.assertEqual(first, "0xba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
            record.write_bytes(b"abc\n")
            self.assertNotEqual(first, commitment(record))
