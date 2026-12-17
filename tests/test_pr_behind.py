#!/usr/bin/env python3
"""Behind PRs: update from main; old SHA review must not carry over."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pr_behind import behind_notice, is_behind, should_update_behind, update_if_behind  # noqa: E402
from review_record import verdict_of  # noqa: E402

SHA = "e" * 40
NEW = "f" * 40


class Behind(unittest.TestCase):
    def test_behind_open_pr_is_updated_when_waiting_or_passing(self) -> None:
        pr = {"draft": False, "state": "open", "mergeable_state": "behind"}
        self.assertTrue(is_behind(pr))
        self.assertTrue(should_update_behind(pr, gate_ok=True, waiting=False))
        self.assertTrue(should_update_behind(pr, gate_ok=False, waiting=True))
        self.assertFalse(should_update_behind(pr, gate_ok=False, waiting=False))

    def test_draft_or_clean_is_not_updated(self) -> None:
        self.assertFalse(
            should_update_behind(
                {"draft": True, "state": "open", "mergeable_state": "behind"},
                True,
                True,
            )
        )
        self.assertFalse(
            should_update_behind(
                {"draft": False, "state": "open", "mergeable_state": "clean"},
                True,
                False,
            )
        )

    def test_old_sha_review_does_not_count_on_new_head(self) -> None:
        rec = {
            "name": "independent-review",
            "head_sha": SHA,
            "conclusion": "success",
            "external_id": SHA,
            "title": "通過",
            "summary": f"獨立審查結論：通過\nhead_sha: {SHA}",
            "event": "repository_dispatch",
            "workflow_path": ".github/workflows/record-independent-review.yml",
        }
        self.assertEqual(verdict_of(rec, SHA), "通過")
        self.assertIsNone(verdict_of(rec, NEW))

    def test_update_if_behind_writes_notice_and_does_not_merge(self) -> None:
        class Gh:
            def __init__(self) -> None:
                self.comments: list[str] = []
                self.updated = False

            def get_pr(self, _n: int) -> dict:
                return {"draft": False, "state": "open", "mergeable_state": "behind"}

            def update_branch(self, _n: int, _sha: str) -> None:
                self.updated = True

            def create_comment(self, _n: int, body: str) -> None:
                self.comments.append(body)

        gh = Gh()
        moved = update_if_behind(gh, 4, SHA, {"ok": True}, lambda _r: False)
        self.assertTrue(moved)
        self.assertTrue(gh.updated)
        self.assertIn("不算", gh.comments[0])

    def test_notice_says_old_review_is_invalid(self) -> None:
        text = behind_notice(SHA, updated=True)
        self.assertIn("BEHIND", text)
        self.assertIn("不算", text)
        self.assertIn(SHA[:12], text)


if __name__ == "__main__":
    unittest.main()
