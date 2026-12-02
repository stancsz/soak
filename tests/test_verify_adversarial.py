import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from soak.runner import run
from soak.verify import verify


class VerifierAdversarialTests(unittest.TestCase):
    def make_run(self, root, case_ids=("good-1", "bad", "good-2"), max_failure_rate=1):
        script = (
            "import json,sys; case=json.load(sys.stdin); "
            "print(json.dumps({'passed': case['id'] != 'bad'}))"
        )
        config = {
            "duration_seconds": 30,
            "timeout_seconds": 2,
            "max_runs": len(case_ids),
            "cases": [{"id": case_id} for case_id in case_ids],
            "command": [sys.executable, "-c", script],
            "gates": {"min_iterations": len(case_ids), "max_failure_rate": max_failure_rate},
        }
        run(config, root)
        return root

    def rewrite_summary(self, root, *, termination=None):
        events = [json.loads(line) for line in (root / "events.jsonl").read_text().splitlines()]
        summary_path = root / "summary.json"
        summary = json.loads(summary_path.read_text())
        failures = sum(event["status"] != "pass" for event in events)
        latencies = sorted(event["elapsed_seconds"] for event in events)
        p95 = latencies[max(0, math.ceil(len(latencies) * .95) - 1)] if latencies else None
        config = json.loads((root / "manifest.json").read_text())["config"]
        violations = []
        if len(events) < config["gates"]["min_iterations"]:
            violations.append("min_iterations")
        if failures / len(events) > config["gates"]["max_failure_rate"]:
            violations.append("max_failure_rate")
        summary.update(
            iterations=len(events),
            failures=failures,
            failure_rate=failures / len(events) if events else 1,
            p95_seconds=p95,
            gate_violations=violations,
            outcome="pass" if events and not violations else "fail",
        )
        if termination:
            summary["termination"] = termination
        summary_path.write_text(json.dumps(summary))

    def test_valid_failed_workload_uses_all_assigned_iterations_as_denominator(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            receipt = verify(root)
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["iterations"], 3)
            self.assertEqual(receipt["failures"], 1)
            self.assertEqual(receipt["workload_outcome"], "pass")

    def test_missing_last_event_cannot_be_relabelled_as_early_duration_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            events = root / "events.jsonl"
            lines = events.read_text().splitlines()
            events.write_text("\n".join(lines[:-1]) + "\n")
            self.rewrite_summary(root, termination="duration")
            with self.assertRaisesRegex(ValueError, "before the configured duration"):
                verify(root)

    def test_fabricated_duplicate_iteration_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            events = root / "events.jsonl"
            rows = [json.loads(line) for line in events.read_text().splitlines()]
            rows[1]["iteration"] = rows[0]["iteration"]
            events.write_text("".join(json.dumps(row) + "\n" for row in rows))
            with self.assertRaisesRegex(ValueError, "event sequence or assigned case mismatch"):
                verify(root)

    def test_fabricated_duplicate_assignment_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            events = root / "events.jsonl"
            rows = [json.loads(line) for line in events.read_text().splitlines()]
            rows[1]["case_id"] = rows[0]["case_id"]
            events.write_text("".join(json.dumps(row) + "\n" for row in rows))
            with self.assertRaisesRegex(ValueError, "event sequence or assigned case mismatch"):
                verify(root)

    def test_forged_failure_denominator_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            summary_path = root / "summary.json"
            summary = json.loads(summary_path.read_text())
            summary["failure_rate"] = 0
            summary["failures"] = 0
            summary_path.write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "summary does not reconcile"):
                verify(root)

    def test_forged_gate_pass_after_failure_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run", max_failure_rate=0)
            summary_path = root / "summary.json"
            summary = json.loads(summary_path.read_text())
            self.assertEqual(summary["outcome"], "fail")
            self.assertIn("max_failure_rate", summary["gate_violations"])
            summary["outcome"] = "pass"
            summary["gate_violations"] = []
            summary_path.write_text(json.dumps(summary))
            with self.assertRaisesRegex(ValueError, "summary does not reconcile"):
                verify(root)

    def test_permanent_fault_run_is_verifiable_while_workload_failures_remain_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = (
                "import json,sys; case=json.load(sys.stdin); "
                "print(json.dumps({'passed': False, 'detail': "
                "json.dumps({'task_id': case['id'], 'attempts': 3, 'terminal_failures': 1})}))"
            )
            config = {
                "duration_seconds": 30,
                "timeout_seconds": 2,
                "max_runs": 3,
                "cases": [{"id": f"task-{index}", "fault_mode": "permanent"} for index in range(3)],
                "command": [sys.executable, "-c", script],
                "gates": {"min_iterations": 3, "max_failure_rate": 1},
            }
            root = Path(tmp) / "run"
            run(config, root)
            receipt = verify(root)
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["iterations"], 3)
            self.assertEqual(receipt["failures"], 3)
            self.assertEqual(receipt["workload_outcome"], "pass")

    def test_semantic_quality_remains_owned_by_the_adapter(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = (
                "import json,sys; case=json.load(sys.stdin); "
                "print(json.dumps({'passed': True, 'detail': 'plausible but degraded output'}))"
            )
            config = {
                "duration_seconds": 30,
                "timeout_seconds": 2,
                "max_runs": 1,
                "cases": [{"id": "expected-correct-output"}],
                "command": [sys.executable, "-c", script],
                "gates": {"min_iterations": 1, "max_failure_rate": 0},
            }
            root = Path(tmp) / "run"
            run(config, root)
            receipt = verify(root)
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["workload_outcome"], "pass")
            self.assertIn("plausible but degraded", (root / "events.jsonl").read_text())

    def test_coordinated_run_directory_rewrite_is_outside_authenticity_guarantee(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.make_run(Path(tmp) / "run")
            events_path = root / "events.jsonl"
            rows = [json.loads(line) for line in events_path.read_text().splitlines()]
            rows[1]["status"] = "pass"
            rows[1]["detail"] = "coordinated rewrite"
            events_path.write_text("".join(json.dumps(row) + "\n" for row in rows))
            self.rewrite_summary(root)
            receipt = verify(root)
            self.assertTrue(receipt["verified"])
            self.assertEqual(receipt["failures"], 0)
            self.assertEqual(receipt["workload_outcome"], "pass")


if __name__ == "__main__":
    unittest.main()
