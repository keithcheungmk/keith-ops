#!/usr/bin/env python3
"""Behind PRs: update from main; old SHA review must not carry over."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from pr_behind import (  # noqa: E402
    behind_notice,
    is_behind,
    latest_ci,
    select_behind_prs,
    should_update_behind,
    should_wake_behind,
    update_if_behind,
    wake_behind_prs,
)
from review_record import verdict_of  # noqa: E402

SHA = "e" * 40
NEW = "f" * 40
BASE = "b" * 40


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

    def test_update_if_behind_dispatches_required_checks_on_new_head(self) -> None:
        class Gh:
            def __init__(self) -> None:
                self.comments: list[str] = []
                self.updated = False
                self.dispatched: list[tuple] = []

            def get_pr(self, _n: int) -> dict:
                return {
                    "draft": False,
                    "state": "open",
                    "mergeable_state": "behind",
                    "head": {"ref": "cursor/post-merge-schedule-f505", "sha": NEW},
                    "base": {"sha": BASE},
                }

            def update_branch(self, _n: int, _sha: str) -> None:
                self.updated = True

            def dispatch_workflow(self, workflow: str, ref: str, inputs=None) -> None:
                self.dispatched.append((workflow, ref, inputs))

            def create_comment(self, _n: int, body: str) -> None:
                self.comments.append(body)

        gh = Gh()
        moved = update_if_behind(gh, 4, SHA, {"ok": True}, lambda _r: False, sleep_fn=lambda _s: None)
        self.assertTrue(moved)
        self.assertTrue(gh.updated)
        self.assertEqual(
            gh.dispatched,
            [
                ("tests.yml", "cursor/post-merge-schedule-f505", None),
                ("mechanical-check.yml", "cursor/post-merge-schedule-f505", {"base_sha": BASE}),
            ],
        )
        self.assertIn("不算", gh.comments[0])
        self.assertIn("workflow_dispatch", gh.comments[0])
        self.assertIn(NEW[:12], gh.comments[0])

    def test_notice_says_old_review_is_invalid(self) -> None:
        text = behind_notice(SHA, updated=True, new_sha=NEW)
        self.assertIn("BEHIND", text)
        self.assertIn("不算", text)
        self.assertIn(SHA[:12], text)
        self.assertIn("workflow_dispatch", text)
        self.assertIn(NEW[:12], text)

    def test_completed_dispatch_beats_waiting_approval_synchronize(self) -> None:
        runs = [
            {
                "id": 10,
                "name": "tests",
                "status": "completed",
                "conclusion": "success",
            },
            {
                "id": 11,
                "name": "tests",
                "status": "in_progress",
                "conclusion": None,
            },
            {
                "id": 12,
                "name": "mechanical-check",
                "status": "completed",
                "conclusion": "success",
            },
        ]
        latest = latest_ci(runs)
        self.assertEqual(latest["tests"]["id"], 10)
        self.assertEqual(latest["tests"]["conclusion"], "success")
        self.assertEqual(latest["mechanical-check"]["id"], 12)

    def test_newer_completed_result_wins_over_older_success(self) -> None:
        runs = [
            {"id": 10, "name": "tests", "status": "completed", "conclusion": "success"},
            {"id": 12, "name": "tests", "status": "completed", "conclusion": "failure"},
        ]
        self.assertEqual(latest_ci(runs)["tests"]["conclusion"], "failure")


def _pr(
    number: int,
    *,
    draft: bool = False,
    behind: bool = True,
    same: bool = True,
    sha: str = SHA,
    ref: str = "feat",
) -> dict:
    head_repo = "keithcheungmk/keith-ops" if same else "other/fork"
    return {
        "number": number,
        "draft": draft,
        "state": "open",
        "mergeable_state": "behind" if behind else "clean",
        "head": {
            "sha": sha,
            "ref": ref,
            "repo": {"full_name": head_repo},
        },
        "base": {"sha": BASE, "repo": {"full_name": "keithcheungmk/keith-ops"}},
    }


class WakeBehindSchedule(unittest.TestCase):
    def test_selects_behind_non_draft_and_skips_drafts(self) -> None:
        pulls = [
            _pr(1, draft=True, ref="cursor/storm-analysis-agent-d5df"),
            _pr(2, draft=True, ref="cursor/openai-mac-storm-e253"),
            _pr(6, draft=False, ref="cursor/post-merge-schedule-f505"),
            _pr(7, draft=False, behind=False, ref="clean-branch"),
            _pr(8, draft=False, same=False, ref="fork-branch"),
        ]
        selected = [p["number"] for p in select_behind_prs(pulls)]
        self.assertEqual(selected, [6])
        self.assertFalse(should_wake_behind(pulls[0]))
        self.assertFalse(should_wake_behind(pulls[1]))
        self.assertTrue(should_wake_behind(pulls[2]))

    def test_schedule_updates_behind_non_draft_and_skips_draft(self) -> None:
        by_number = {
            1: _pr(1, draft=True, ref="draft-one"),
            2: _pr(2, draft=True, ref="draft-two"),
            6: _pr(6, draft=False, sha=SHA, ref="ready-branch"),
        }

        class Gh:
            def __init__(self) -> None:
                self.got: list[int] = []
                self.updated: list[int] = []
                self.dispatched: list[tuple] = []
                self.comments: list[tuple] = []

            def get_pr(self, number: int) -> dict:
                self.got.append(number)
                if number == 6 and self.updated:
                    return _pr(6, draft=False, sha=NEW, ref="ready-branch")
                return by_number[number]

            def update_branch(self, number: int, _sha: str) -> None:
                self.updated.append(number)

            def dispatch_workflow(self, workflow: str, ref: str, inputs=None) -> None:
                self.dispatched.append((workflow, ref, inputs))

            def create_comment(self, number: int, body: str) -> None:
                self.comments.append((number, body))

        gh = Gh()
        woke = wake_behind_prs(gh, list(by_number.values()), sleep_fn=lambda _s: None)
        self.assertEqual(woke, [6])
        self.assertNotIn(1, gh.got)
        self.assertNotIn(2, gh.got)
        self.assertEqual(gh.updated, [6])
        self.assertEqual(
            gh.dispatched,
            [
                ("tests.yml", "ready-branch", None),
                ("mechanical-check.yml", "ready-branch", {"base_sha": BASE}),
            ],
        )
        self.assertIn("不算", gh.comments[0][1])


if __name__ == "__main__":
    unittest.main()
