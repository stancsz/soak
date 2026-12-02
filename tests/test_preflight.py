import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from soak.preflight import preflight


class PreflightTests(unittest.TestCase):
    def test_live_config_requires_exact_identity_and_declared_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "live.json"
            path.write_text(json.dumps({
                "duration_seconds": 60,
                "timeout_seconds": 10,
                "max_runs": 3,
                "live_target": {
                    "provider": "gateway",
                    "harness": "agent-cli",
                    "model_id": "model-exact-id",
                    "model_revision": "revision-123",
                },
                "provider_spend_cap_usd": 1.25,
                "spend_cap_enforcement": "gateway",
                "spend_cap_evidence": "gateway budget policy rev 7",
                "integrity_key_env": "SOAK_TEST_INTEGRITY_KEY",
            }), encoding="utf-8")
            with patch.dict(os.environ, {"SOAK_TEST_INTEGRITY_KEY": "x" * 40}):
                result = preflight(path)
            self.assertTrue(result["ready"])
            self.assertEqual(result["provider_calls"], 0)
            self.assertEqual(result["spend_cap_attestation"], "operator_declared_unverified")

    def test_selected_clinic_live_config_fails_before_provider_call(self):
        result = preflight(Path(__file__).parents[1] / "examples" / "clinic-real-soak.json")
        self.assertFalse(result["ready"])
        self.assertEqual(result["provider_calls"], 0)
        self.assertIn("live_target_missing", result["errors"])
        self.assertIn("provider_spend_cap_missing_or_invalid", result["errors"])
        self.assertIn("integrity_key_missing_or_invalid", result["errors"])

    def test_cli_reports_missing_live_guards(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "live.json"
            path.write_text("{}", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "soak.cli", "preflight", str(path)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 2)
            output = json.loads(result.stdout)
            self.assertFalse(output["ready"])
            self.assertEqual(output["provider_calls"], 0)


if __name__ == "__main__":
    unittest.main()
