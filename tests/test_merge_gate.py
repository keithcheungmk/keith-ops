#!/usr/bin/env python3
"""Gate evaluation: green CI without independent-review must not pass."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from merge_gate import evaluate_gate, failure_items, touches_policy  # noqa: E402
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

    def test_policy_paths_block_auto_merge(self) -> None:
        self.assertTrue(
            touches_policy(["README.md", ".github/workflows/merge-gate.yml"])
        )
        self.assertTrue(
            touches_policy([".github/workflows/record-independent-review.yml"])
        )
        self.assertFalse(touches_policy(["docs/design/TEMPLATE.md"]))


if __name__ == "__main__":
    unittest.main()
