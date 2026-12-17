#!/usr/bin/env python3
"""Independent-review: only dispatch records on this head SHA count."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from merge_gate import evaluate_gate  # noqa: E402
from review_record import (  # noqa: E402
    CHANGES,
    PASS,
    check_to_record,
    gate_exit_code,
    parse_run_id,
    parse_run_id_from_check,
    pick_latest_valid,
    verdict_of,
    waiting_for_review,
)

SHA = "a" * 40
OLD = "b" * 40


def _ci() -> dict:
    done = {
        "status": "completed",
        "conclusion": "success",
        "started_at": "2026-12-17T00:00:00Z",
        "completed_at": "2026-12-17T00:01:00Z",
    }
    return {"tests": {"name": "tests", **done}, "mechanical-check": {"name": "mechanical-check", **done}}


def _record(*, sha=SHA, event="repository_dispatch", path=".github/workflows/record-independent-review.yml",
            conclusion="success", title=PASS, summary=None, name="independent-review", rid=1) -> dict:
    return {
        "id": rid,
        "name": name,
        "head_sha": sha,
        "conclusion": conclusion,
        "external_id": sha,
        "title": title,
        "summary": summary or f"獨立審查結論：{title}\nhead_sha: {sha}",
        "event": event,
        "workflow_path": path,
    }


class ReviewRecord(unittest.TestCase):
    def test_pull_request_job_cannot_self_pass(self) -> None:
        fake = _record(event="pull_request", path=".github/workflows/independent-review.yml")
        self.assertIsNone(verdict_of(fake, SHA))
        result = evaluate_gate(_ci(), pick_latest_valid([fake], SHA), SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])

    def test_ci_green_without_review_record_does_not_merge(self) -> None:
        result = evaluate_gate(_ci(), None, SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])

    def test_old_sha_pass_does_not_count(self) -> None:
        old_pass = _record(sha=OLD, title=PASS, conclusion="success")
        self.assertIsNone(verdict_of(old_pass, SHA))
        result = evaluate_gate(_ci(), pick_latest_valid([old_pass], SHA), SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["missing"])

    def test_dispatch_pass_on_current_sha_counts(self) -> None:
        rec = _record()
        self.assertEqual(verdict_of(rec, SHA), PASS)
        result = evaluate_gate(_ci(), rec, SHA)
        self.assertTrue(result["ok"])
        self.assertEqual(result["review_verdict"], PASS)

    def test_dispatch_changes_requested_blocks_merge(self) -> None:
        rec = _record(conclusion="failure", title=CHANGES)
        self.assertEqual(verdict_of(rec, SHA), CHANGES)
        result = evaluate_gate(_ci(), rec, SHA)
        self.assertFalse(result["ok"])
        self.assertIn("independent-review", result["failed"])
        self.assertEqual(gate_exit_code(result), 1)

    def test_workflow_dispatch_also_counts(self) -> None:
        rec = _record(event="workflow_dispatch")
        self.assertEqual(verdict_of(rec, SHA), PASS)

    def test_plain_runs_url_is_not_workflow_run_id(self) -> None:
        url = "https://github.com/keithcheungmk/keith-ops/runs/154056724864"
        self.assertIsNone(parse_run_id(url))

    def test_summary_run_id_counts_when_details_url_is_check_run(self) -> None:
        check_url = "https://github.com/keithcheungmk/keith-ops/runs/154056724864"
        wf_id = 49979431133
        summary = (
            f"獨立審查結論：{PASS}\n"
            f"head_sha: {SHA}\n"
            "source: record-independent-review\n"
            "event: repository_dispatch\n"
            f"run_id: {wf_id}\n"
        )
        check = {
            "id": 154056724864,
            "name": "independent-review",
            "head_sha": SHA,
            "conclusion": "success",
            "external_id": SHA,
            "details_url": check_url,
            "html_url": check_url,
            "output": {"title": PASS, "summary": summary},
        }
        self.assertEqual(parse_run_id_from_check(check), wf_id)
        rec = check_to_record(
            check,
            {
                "event": "repository_dispatch",
                "path": ".github/workflows/record-independent-review.yml",
            },
            SHA,
        )
        self.assertEqual(verdict_of(rec, SHA), PASS)
        result = evaluate_gate(_ci(), rec, SHA)
        self.assertTrue(result["ok"])
        self.assertEqual(result["review_verdict"], PASS)

    def test_actions_runs_url_still_preferred(self) -> None:
        blob = (
            "https://github.com/org/repo/actions/runs/111\n"
            "https://github.com/org/repo/runs/222\n"
            "run_id: 333\n"
        )
        self.assertEqual(parse_run_id(blob), 111)

    def test_waiting_does_not_fail_the_job(self) -> None:
        wait = evaluate_gate(_ci(), None, SHA)
        self.assertTrue(waiting_for_review(wait))
        self.assertEqual(gate_exit_code(wait), 0)
        fail = evaluate_gate({"tests": _ci()["tests"]}, None, SHA)
        self.assertEqual(gate_exit_code(fail), 1)


class MechanicalAbsorbedRules(unittest.TestCase):
    def test_code_change_without_design_fails_mechanical(self) -> None:
        from mechanical_check import check  # noqa: E402

        errors = check(["scripts/made_up.py"])
        self.assertTrue(any("設計文件" in e for e in errors), errors)


if __name__ == "__main__":
    unittest.main()
