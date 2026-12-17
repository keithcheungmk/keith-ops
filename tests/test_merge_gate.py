#!/usr/bin/env python3
"""Gate evaluation: green CI without independent-review must not pass."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from merge_gate import evaluate_checks, failure_items, touches_policy  # noqa: E402


def _run(name: str, conclusion: str, status: str = "completed") -> dict:
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": "2026-12-17T00:00:00Z",
        "completed_at": "2026-12-17T00:01:00Z",
    }


class EvaluateChecks(unittest.TestCase):
    def test_ci_green_without_review_is_not_ok(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
        }
        result = evaluate_checks(latest)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])
        self.assertTrue(any("independent-review" in item for item in failure_items(result)))

    def test_skipped_review_is_not_evidence(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
            "independent-review": {
                "name": "independent-review",
                "status": "completed",
                "conclusion": "skipped",
                "started_at": "2026-12-17T00:00:00Z",
                "completed_at": "2026-12-17T00:00:01Z",
            },
        }
        result = evaluate_checks(latest)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["no_evidence"])

    def test_all_three_success_with_timestamps_is_ok(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
            "independent-review": _run("independent-review", "success"),
        }
        result = evaluate_checks(latest)
        self.assertTrue(result["ok"])
        self.assertEqual(result["passed"], ["tests", "mechanical-check", "independent-review"])

    def test_review_in_progress_is_no_evidence(self) -> None:
        latest = {
            "tests": _run("tests", "success"),
            "mechanical-check": _run("mechanical-check", "success"),
            "independent-review": {
                "name": "independent-review",
                "status": "in_progress",
                "conclusion": None,
                "started_at": "2026-12-17T00:00:00Z",
                "completed_at": None,
            },
        }
        result = evaluate_checks(latest)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["no_evidence"])

    def test_policy_paths_block_auto_merge(self) -> None:
        self.assertTrue(
            touches_policy(["README.md", ".github/workflows/merge-gate.yml"])
        )
        self.assertFalse(touches_policy(["docs/design/TEMPLATE.md"]))


if __name__ == "__main__":
    unittest.main()
