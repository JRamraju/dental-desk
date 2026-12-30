"""Pure path/integrity tests; Windows DPAPI and ACL tests run separately."""
import io
import sys
from pathlib import Path
import tarfile
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from private_backup import safe_parts, inspect_archive, extract_storage, sha256


class BackupTests(unittest.TestCase):
    def test_paths(self):
        self.assertEqual(safe_parts("documents/a.pdf"), ("documents", "a.pdf"))
        for name in ("../outside", "/absolute", "C:/outside", "x\\y", "a/../b",
                     "a/CON.txt", "a/normal:stream", "a/trailing.", "a/trailing "):
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                safe_parts(name)

    def test_rejects_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "storage.tar.gz"
            with tarfile.open(path, "w:gz") as tar:
                item = tarfile.TarInfo("link")
                item.type = tarfile.SYMTYPE
                item.linkname = "../outside"
                tar.addfile(item)
            with self.assertRaises(RuntimeError):
                inspect_archive(path)

    def test_restore_regular_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "storage.tar.gz"
            with tarfile.open(path, "w:gz") as tar:
                item = tarfile.TarInfo("documents/a.pdf")
                item.size = 3
                tar.addfile(item, io.BytesIO(b"pdf"))
            target = Path(tmp) / "restored"
            extract_storage(path, target)
            self.assertEqual((target / "documents/a.pdf").read_bytes(), b"pdf")
            self.assertEqual(len(sha256(target / "documents/a.pdf")), 64)
