#!/usr/bin/env python3
"""Gate evaluation: green CI without independent-review must not pass."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from merge_gate import evaluate_gate, failure_items, next_round_state, touches_policy  # noqa: E402
from review_record import counts_as_correction, gate_exit_code, waiting_for_review  # noqa: E402
from review_record import PASS  # noqa: E402

SHA = "c" * 40


def _run(name: str, conclusion: str, status: str = "completed") -> dict:
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": "2026-12-17T00:00:00Z",
        "completed_at": "2026-12-17T00:01:00Z",
    }


class EvaluateGate(unittest.TestCase):
    def test_ci_green_without_review_is_not_ok(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
        }
        result = evaluate_gate(latest, None, SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])
        self.assertTrue(any("independent-review" in item for item in failure_items(result)))

    def test_pr_check_named_independent_review_is_not_ok(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
            "independent-review": _run("independent-review", "success"),
        }
        result = evaluate_gate(latest, None, SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])

    def test_dispatch_review_plus_ci_is_ok(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
        }
        review = {
            "id": 9,
            "name": "independent-review",
            "head_sha": SHA,
            "conclusion": "success",
            "external_id": SHA,
            "title": PASS,
            "summary": f"獨立審查結論：{PASS}\nhead_sha: {SHA}",
            "event": "repository_dispatch",
            "workflow_path": ".github/workflows/record-independent-review.yml",
        }
        result = evaluate_gate(latest, review, SHA)
        self.assertTrue(result["ok"])
        self.assertEqual(result["review_verdict"], PASS)

    def test_waiting_for_review_does_not_count_rounds_or_stall(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
        }
        result = evaluate_gate(latest, None, SHA)
        self.assertTrue(waiting_for_review(result))
        self.assertFalse(counts_as_correction(result))
        state = {"rounds": 0, "failed_shas": []}
        for i, sha in enumerate([("d" * 39) + str(i) for i in range(4)], start=1):
            wait = evaluate_gate(latest, None, sha)
            state = next_round_state(state, sha, wait)
            self.assertEqual(state["rounds"], 0, msg=f"wait {i}")
            self.assertFalse(state["stalled"])
            self.assertTrue(state["waiting"])
        self.assertEqual(gate_exit_code(result), 0)

    def test_changes_requested_counts_a_round(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
        }
        review = {
            "id": 1,
            "name": "independent-review",
            "head_sha": SHA,
            "conclusion": "failure",
            "external_id": SHA,
            "title": "要改",
            "summary": f"獨立審查結論：要改\nhead_sha: {SHA}",
            "event": "repository_dispatch",
            "workflow_path": ".github/workflows/record-independent-review.yml",
        }
        result = evaluate_gate(latest, review, SHA)
        self.assertFalse(waiting_for_review(result))
        self.assertTrue(counts_as_correction(result))
        state = next_round_state({"rounds": 0, "failed_shas": []}, SHA, result)
        self.assertEqual(state["rounds"], 1)
        self.assertFalse(state["stalled"])

    def test_ci_failure_counts_even_if_review_missing(self) -> None:
        latest = {"tests": _run("tests", "failure"), "mechanical-check": _run("mechanical-check", "success")}
        result = evaluate_gate(latest, None, SHA)
        self.assertTrue(counts_as_correction(result))
        self.assertFalse(waiting_for_review(result))

    def test_policy_paths_block_auto_merge(self) -> None:
        self.assertTrue(
            touches_policy(["README.md", ".github/workflows/merge-gate.yml"])
        )
        self.assertTrue(
            touches_policy([".github/workflows/record-independent-review.yml"])
        )
        self.assertTrue(
            touches_policy([".github/workflows/post-merge-verify.yml"])
        )
        self.assertFalse(touches_policy(["docs/design/TEMPLATE.md"]))
        self.assertFalse(touches_policy([".github/workflows/tests.yml"]))


if __name__ == "__main__":
    unittest.main()
