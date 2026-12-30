"""Portable tests for the reviewed runtime-input contract; no build required."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "build_installer", Path(__file__).resolve().parents[1] / "build-installer.py"
)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class RuntimeInputsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = {
            "architecture": "x86_64",
            "reviewed_redistribution": True,
            "sources": {},
            "files": {},
        }
        for part in builder.PARTS:
            folder = self.root / part
            folder.mkdir()
            (folder / "fixture.txt").write_text(part, encoding="utf-8")
            self.manifest["files"][part] = builder.inventory(folder)
            self.manifest["sources"][part] = {
                "origin": "synthetic test fixture",
                "version": "test",
                "source_sha256": "a" * 64,
                "review_notes": "test only",
            }

    def test_exact_inventory(self):
        builder.validate_inputs(self.root, self.manifest)

    def test_tampered_file(self):
        (self.root / "node" / "fixture.txt").write_text("changed", encoding="utf-8")
        with self.assertRaises(RuntimeError):
            builder.validate_inputs(self.root, self.manifest)

    def test_unreviewed_or_missing_provenance(self):
        self.manifest["reviewed_redistribution"] = "true"
        with self.assertRaises(RuntimeError):
            builder.validate_inputs(self.root, self.manifest)
        self.manifest["reviewed_redistribution"] = True
        del self.manifest["sources"]["node"]["origin"]
        with self.assertRaises(RuntimeError):
            builder.validate_inputs(self.root, self.manifest)

    def test_unexpected_file(self):
        (self.root / "postgres" / "extra.txt").touch()
        with self.assertRaises(RuntimeError):
            builder.validate_inputs(self.root, self.manifest)


if __name__ == "__main__":
    unittest.main()
