#!/usr/bin/env python3
"""Independent review is a separate verdict from CI green."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from independent_review import review  # noqa: E402


class IndependentReview(unittest.TestCase):
    def test_code_change_without_design_is_changes_requested(self) -> None:
        passed, issues, report = review(["scripts/made_up.py"])
        self.assertFalse(passed)
        self.assertIn("要改", report)
        self.assertTrue(issues)

    def test_current_gate_tree_can_pass_review(self) -> None:
        files = [
            ".github/workflows/tests.yml",
            ".github/workflows/mechanical-check.yml",
            ".github/workflows/independent-review.yml",
            ".github/workflows/merge-gate.yml",
            "docs/design/merge-gate-trial.md",
            "scripts/check_design.py",
        ]
        passed, issues, report = review(files)
        self.assertTrue(passed, msg=report)
        self.assertIn("通過", report)
        self.assertEqual(issues, [])
