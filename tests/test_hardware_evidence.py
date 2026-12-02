import json
import os
import sys
import unittest.mock
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.validate_hardware_evidence import validate_report
import tools.validate_hardware_evidence as evidence_module


class HardwareEvidenceTests(unittest.TestCase):
    def _base(self, test_class="automated_host", result="passed"):
        data = {
            "schema_version": 1,
            "test_class": test_class,
            "target": "H700 preflight",
            "commit": "a" * 40,
            "tested_at_utc": "2026-12-01T10:00:00Z",
            "result": result,
            "tests": [{"id": "boot-preflight", "result": result}],
            "evidence": [],
        }
        if test_class == "automated_host":
            data["runner"] = "ubuntu-latest"
        else:
            data.update({
                "device_model": "Anbernic RG35XX H",
                "firmware": "muOS Andromeda (record exact build)",
                "os_build": "record exact image/build identifier",
            })
        return data

    def _write(self, root, data):
        path = root / "report.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_accepts_host_report_without_device_claims(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), self._base())
            self.assertEqual(validate_report(path), [])

    def test_accepts_physical_report_with_existing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "boot.log").write_text("captured boot output", encoding="utf-8")
            data = self._base("physical_device")
            data["evidence"] = ["boot.log"]
            path = self._write(root, data)
            self.assertEqual(validate_report(path), [])

    def test_rejects_overall_pass_with_failed_or_blocked_test(self):
        for test_result in ("failed", "blocked"):
            with self.subTest(test_result=test_result), tempfile.TemporaryDirectory() as tmp:
                data = self._base()
                data["tests"][0]["result"] = test_result
                path = self._write(Path(tmp), data)
                self.assertTrue(any("overall passed result" in error for error in validate_report(path)))

    def test_failed_and_blocked_reports_need_matching_test_outcomes(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base(result="failed")
            data["tests"][0]["result"] = "passed"
            path = self._write(Path(tmp), data)
            self.assertTrue(any("requires at least one failed test" in error for error in validate_report(path)))
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base(result="blocked")
            data["tests"][0]["result"] = "passed"
            path = self._write(Path(tmp), data)
            self.assertTrue(any("requires at least one blocked test" in error for error in validate_report(path)))

    def test_rejects_boolean_schema_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base()
            data["schema_version"] = True
            path = self._write(Path(tmp), data)
            self.assertTrue(any("schema_version must be 1" in error for error in validate_report(path)))

    def test_rejects_non_string_enum_values_without_crashing(self):
        cases = (
            ("test_class", []),
            ("result", {}),
        )
        for field, value in cases:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                data = self._base()
                data[field] = value
                path = self._write(Path(tmp), data)
                errors = validate_report(path)
                self.assertTrue(any(field in error for error in errors))
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base()
            data["tests"][0]["result"] = []
            path = self._write(Path(tmp), data)
            self.assertTrue(any("tests[0].result" in error for error in validate_report(path)))

    def test_rejects_non_utc_timestamp_offset(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base()
            data["tested_at_utc"] = "2026-12-01T11:00:00+01:00"
            path = self._write(Path(tmp), data)
            self.assertTrue(any("must be UTC" in error for error in validate_report(path)))

    def test_rejects_physical_pass_without_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(Path(tmp), self._base("physical_device"))
            self.assertTrue(any("requires evidence files" in error for error in validate_report(path)))

    def test_rejects_host_report_that_claims_a_device(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base()
            data["device_model"] = "RG35XX H"
            path = self._write(Path(tmp), data)
            self.assertTrue(any("must not claim physical-device identity" in error for error in validate_report(path)))

    def test_rejects_traversal_and_missing_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = self._base("physical_device")
            data["evidence"] = ["../outside.log", "missing.log"]
            path = self._write(Path(tmp), data)
            errors = validate_report(path)
            self.assertTrue(any("escapes" in error for error in errors))
            self.assertTrue(any("missing or not a regular file" in error for error in errors))

    def test_rejects_symlinked_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "owned.log"
            target.write_text("keep", encoding="utf-8")
            alias = root / "evidence.log"
            try:
                alias.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks are not supported on this runner")
            data = self._base("physical_device")
            data["evidence"] = ["evidence.log"]
            path = self._write(root, data)
            self.assertTrue(any("symlink" in error for error in validate_report(path)))

    def test_rejects_report_path_with_symlink_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_dir = root / "real"
            real_dir.mkdir()
            data = self._base()
            self._write(real_dir, data)
            alias = root / "alias"
            try:
                alias.symlink_to(real_dir, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("directory symlinks are not supported on this runner")
            errors = validate_report(alias / "report.json")
            self.assertTrue(any("report path must not contain symlink components" in error for error in errors))


    def test_rejects_oversized_evidence_report_before_json_parsing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_bytes(b'{"data":"' + b"x" * 64 + b'"}')
            with unittest.mock.patch.object(evidence_module, "MAX_REPORT_BYTES", 32):
                errors = validate_report(path)
            self.assertTrue(any("exceeds 32-byte limit" in error for error in errors))

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO test requires POSIX")
    def test_rejects_non_regular_evidence_report_without_reading(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            os.mkfifo(path)
            errors = validate_report(path)
            self.assertTrue(any("must be a regular file" in error for error in errors))




    def test_rejects_duplicate_json_keys_at_root_and_nested_levels(self):
        for payload in (
            '{"schema_version": 1, "schema_version": 1}',
            '{"schema_version": 1, "tests": [{"id": "boot", "id": "other", "result": "passed"}]}',
        ):
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "report.json"
                path.write_text(payload, encoding="utf-8")
                errors = validate_report(path)
                self.assertTrue(any("duplicate JSON object key" in error for error in errors))

    def test_bounds_evidence_count_and_utf8_path_length(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = self._base("physical_device", result="blocked")
            data["tests"][0]["result"] = "blocked"
            data["evidence"] = ["x" * 241]
            path = self._write(root, data)
            self.assertTrue(any("240-byte path limit" in error for error in validate_report(path)))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = self._base("physical_device", result="blocked")
            data["tests"][0]["result"] = "blocked"
            data["evidence"] = ["missing-%03d.log" % index for index in range(evidence_module.MAX_EVIDENCE_FILES + 1)]
            path = self._write(root, data)
            self.assertTrue(any("exceeds 128 files" in error for error in validate_report(path)))


if __name__ == "__main__":
    unittest.main()
