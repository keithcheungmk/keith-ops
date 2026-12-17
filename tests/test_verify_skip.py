#!/usr/bin/env python3
"""Post-merge verify skip: already verified SHA must not roll back again."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from rollback_main import should_skip_rollback  # noqa: E402
from verify_skip import (  # noqa: E402
    SKIP_ROLLED_BACK,
    SKIP_VERIFIED,
    VERIFY,
    decide,
)


def _run(name: str, status: str, conclusion: str | None, rid: int = 1) -> dict:
    return {"id": rid, "name": name, "status": status, "conclusion": conclusion}


class VerifySkip(unittest.TestCase):
    def test_first_landing_must_verify(self) -> None:
        self.assertEqual(decide("feat: land", []), VERIFY)
        self.assertEqual(
            decide("feat: land", [_run("verify-main", "in_progress", None)]),
            VERIFY,
        )

    def test_successful_verify_is_not_repeated(self) -> None:
        runs = [
            _run("verify-main", "completed", "success", 9),
            _run("verify-main", "in_progress", None, 10),
        ]
        self.assertEqual(decide("feat: land", runs), SKIP_VERIFIED)

    def test_successful_rollback_is_not_repeated(self) -> None:
        runs = [
            _run("verify-main", "completed", "failure", 1),
            _run("rollback", "completed", "success", 2),
        ]
        self.assertEqual(decide("feat: land", runs), SKIP_ROLLED_BACK)

    def test_failed_rollback_without_revert_pr_retries(self) -> None:
        runs = [
            _run("verify-main", "completed", "failure", 1),
            _run("rollback", "completed", "failure", 2),
        ]
        self.assertEqual(decide("feat: land", runs, revert_pr_open=False), VERIFY)

    def test_failed_rollback_with_open_revert_pr_does_not_retry(self) -> None:
        runs = [
            _run("verify-main", "completed", "failure", 1),
            _run("rollback", "completed", "failure", 2),
        ]
        self.assertEqual(decide("feat: land", runs, revert_pr_open=True), SKIP_ROLLED_BACK)

    def test_revert_commit_skips(self) -> None:
        self.assertEqual(decide("Revert 落地提交", []), SKIP_VERIFIED)
        self.assertEqual(decide("gate-revert-abcd 回退", []), SKIP_VERIFIED)

    def test_failed_verify_without_rollback_still_verifies(self) -> None:
        self.assertEqual(
            decide("feat: land", [_run("verify-main", "completed", "failure")]),
            VERIFY,
        )

    def test_open_revert_pr_skips_retry_but_is_not_completed_rollback(self) -> None:
        self.assertTrue(should_skip_rollback("Revert abc", False))
        self.assertTrue(should_skip_rollback("feat: land", True))
        self.assertFalse(should_skip_rollback("feat: land", False))
        self.assertEqual(decide("feat: land", [], revert_pr_open=True), SKIP_ROLLED_BACK)


if __name__ == "__main__":
    unittest.main()
