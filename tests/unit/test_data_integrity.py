# Data manifest hashes match on Windows and Linux.
"""Regression checks for portable, fail-closed source-data inventory validation."""

import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.check_data_integrity import compare, describe_file, inventory, is_data_path


class DataIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)

    def write(self, path, data):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return path

    def test_windows_and_linux_text_checkouts_share_identity(self):
        path = self.write("golden_dataset/golden_claims.jsonl", b'{"label":"SUPPORTED"}\r\n')
        windows = describe_file(self.root, path)
        self.write(path, b'{"label":"SUPPORTED"}\n')
        self.assertEqual(windows, describe_file(self.root, path))
        self.assertEqual(windows["records"], 1)

    def test_runtime_catalog_preserves_exact_fingerprint(self):
        path = self.write("configs/fred_catalog.json", b'{"series": []}\r\n')
        before = describe_file(self.root, path)
        self.write(path, b'{"series": []}\n')
        self.assertNotEqual(before["sha256"], describe_file(self.root, path)["sha256"])
        self.assertEqual(before["hash_mode"], "raw")

    def test_runtime_catalog_rejects_missing_or_invalid_stock_flow(self):
        for data in (b'{"series": [{"id":"S"}]}', b'{"series": [{"id":"S","stock_flow":"unknown"}]}'):
            with self.subTest(data=data):
                path = self.write("configs/fred_catalog.json", data)
                with self.assertRaisesRegex(ValueError, "stock_flow for: S"):
                    describe_file(self.root, path)

    def test_label_change_is_detected_without_rewriting_source(self):
        path = self.write("golden_dataset/golden_claims.jsonl", b'{"label":"SUPPORTED"}\n')
        expected = inventory(self.root, [path])
        changed = b'{"label":"REFUTED"}\n'
        self.write(path, changed)
        self.assertEqual(compare(expected, inventory(self.root, [path])), [f"Changed data or metadata: {path}"])
        self.assertEqual((self.root / path).read_bytes(), changed)

    def test_added_and_removed_data_cannot_disappear_from_coverage(self):
        first = self.write("ml/data/evaluation/first.json", b'[]\n')
        second = self.write("ml/data/evaluation/second.json", b'[]\n')
        expected = inventory(self.root, [first])
        self.assertEqual(compare(expected, inventory(self.root, [second])), [
            f"Unregistered data: {second}", f"Missing versioned data: {first}",
        ])

    def test_duplicate_manifest_path_is_rejected(self):
        path = self.write("tests/fixtures/test.json", b'[]\n')
        actual = inventory(self.root, [path])
        expected = copy.deepcopy(actual)
        expected["files"].append(expected["files"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            compare(expected, actual)

    def test_malformed_jsonl_fails_instead_of_recording_bad_data(self):
        path = self.write("golden_dataset/checks.jsonl", b'{}\nnot-json\n')
        with self.assertRaises(json.JSONDecodeError):
            describe_file(self.root, path)

    def test_dvc_pointer_hash_changes_are_detected_without_bulk_data(self):
        path = self.write("data/index-backup.dvc", b'outs:\n- md5: old.dir\n  path: index-backup\n')
        expected = inventory(self.root, [path])
        self.write(path, b'outs:\n- md5: new.dir\n  path: index-backup\n')
        self.assertTrue(compare(expected, inventory(self.root, [path])))
        self.assertFalse((self.root / "data/index-backup").exists())

    def test_build_locks_and_inventory_itself_are_not_datasets(self):
        for path in ("apps/web/package-lock.json", "data/manifest.json", "artifacts/cache.json"):
            self.assertFalse(is_data_path(path))
        self.assertTrue(is_data_path("experiments/harel/example/data/train.jsonl"))

    def test_outside_repository_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "escapes repository"):
            describe_file(self.root, "../outside.json")




class BinaryRecordingTests(unittest.TestCase):
    def test_compressed_recordings_preserve_binary_identity(self):
        import hashlib

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            relative = "tests/fixtures/jev/recordings.json.gz"
            target = root / relative
            target.parent.mkdir(parents=True)
            raw = b"\x1f\x8b\r\n\x00\xff"
            target.write_bytes(raw)
            self.assertTrue(is_data_path(relative))
            self.assertTrue(is_data_path("experiments/example/results/evidence.zip"))
            result = describe_file(root, relative)
            self.assertEqual(result["hash_mode"], "raw")
            self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    unittest.main()
