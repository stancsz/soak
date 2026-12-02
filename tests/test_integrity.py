import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from soak.runner import run
from soak.verify import verify


class RunAuthenticityTests(unittest.TestCase):
    secret = "test-only-integrity-key-32-bytes-long!!"
    env_name = "SOAK_TEST_INTEGRITY_KEY"

    def config(self, *, signed=True):
        config = {
            "duration_seconds": 10,
            "timeout_seconds": 2,
            "max_runs": 1,
            "cases": [{"id": "control"}],
            "command": [sys.executable, "-c", "print('{\"passed\":true}')"],
            "gates": {"min_iterations": 1, "max_failure_rate": 0},
        }
        if signed:
            config["integrity_key_env"] = self.env_name
        return config

    def make_run(self, root, *, signed=True):
        with patch.dict(os.environ, {self.env_name: self.secret}):
            run(self.config(signed=signed), root)
        return root

    def test_signed_receipt_verifies_without_persisting_secret(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            with patch.dict(os.environ, {self.env_name: self.secret}):
                receipt = verify(root, require_authenticity=True)
                result = subprocess.run(
                    [sys.executable, "-m", "soak.cli", "verify", str(root), "--require-authenticity"],
                    capture_output=True, text=True, check=False,
                )
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["authenticity"], "authenticated")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["authenticity"], "authenticated")
            self.assertIn(self.env_name, (root / "integrity.json").read_text())
            for path in root.iterdir():
                self.assertNotIn(self.secret.encode(), path.read_bytes())

    def test_strict_cli_rejects_an_unsigned_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run", signed=False)
            ordinary = verify(root)
            self.assertEqual(ordinary["authenticity"], "unattested")
            result = subprocess.run(
                [sys.executable, "-m", "soak.cli", "verify", str(root), "--require-authenticity"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("strict verification requires an authenticated run", result.stderr)

    def test_strict_verification_rejects_coordinated_event_and_summary_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            events = root / "events.jsonl"
            event = json.loads(events.read_text().splitlines()[0])
            event["status"] = "fail"
            events.write_text(json.dumps(event) + "\n")
            summary_path = root / "summary.json"
            summary = json.loads(summary_path.read_text())
            summary.update(failures=1, failure_rate=1, outcome="fail", gate_violations=["max_failure_rate"])
            summary_path.write_text(json.dumps(summary))
            with patch.dict(os.environ, {self.env_name: self.secret}), self.assertRaisesRegex(
                ValueError, "run artifact authentication failed"
            ):
                verify(root, require_authenticity=True)

    def test_signature_covers_manifest_events_and_summary(self):
        for name in ("manifest.json", "events.jsonl", "summary.json"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                original = self.make_run(Path(tmp) / "original")
                altered = Path(tmp) / "altered"
                shutil.copytree(original, altered)
                path = altered / name
                path.write_bytes(path.read_bytes() + b" ")
                with patch.dict(os.environ, {self.env_name: self.secret}), self.assertRaisesRegex(
                    ValueError, "run artifact authentication failed"
                ):
                    verify(altered)

    def test_rewritten_signature_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            integrity_path = root / "integrity.json"
            integrity = json.loads(integrity_path.read_text())
            integrity["signature"] = "0" * 64
            integrity_path.write_text(json.dumps(integrity))
            with patch.dict(os.environ, {self.env_name: self.secret}), self.assertRaisesRegex(
                ValueError, "run artifact authentication failed"
            ):
                verify(root, require_authenticity=True)

    def test_missing_key_fails_before_creating_run_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "run"
            with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(
                ValueError, "must contain at least 32 UTF-8 bytes"
            ):
                run(self.config(), output)
            self.assertFalse(output.exists())

    def test_deleted_signature_cannot_downgrade_configured_signed_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            (root / "integrity.json").unlink()
            with self.assertRaisesRegex(ValueError, "authenticated run is missing integrity.json"):
                verify(root)


if __name__ == "__main__":
    unittest.main()
