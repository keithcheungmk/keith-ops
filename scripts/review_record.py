#!/usr/bin/env python3
"""Independent-review record rules: current head SHA, external source only.

A pull_request/push check named independent-review is not a review.
Only a completed check from record-independent-review.yml triggered by
repository_dispatch or workflow_dispatch, attached to this SHA, counts.
Verdict is 通過 or 要改. Missing or wrong SHA → no pass.
"""

from __future__ import annotations

import re

REVIEW_NAME = "independent-review"
RECORD_WORKFLOW = "record-independent-review.yml"
ALLOWED_EVENTS = frozenset({"repository_dispatch", "workflow_dispatch"})
PASS = "通過"
CHANGES = "要改"
ACTIONS_RUN_RE = re.compile(r"/actions/runs/(\d+)")
SUMMARY_RUN_RE = re.compile(r"(?im)^run_id:\s*(\d+)\s*$")


def parse_run_id(text: str | None) -> int | None:
    """Workflow run id from /actions/runs/<id> or summary `run_id:`.

    GitHub often sets check html_url/details_url to /runs/<check_run_id>,
    which is not a workflow run id and must not be used.
    """
    blob = text or ""
    match = ACTIONS_RUN_RE.search(blob)
    if match:
        return int(match.group(1))
    match = SUMMARY_RUN_RE.search(blob)
    return int(match.group(1)) if match else None


def parse_run_id_from_check(run: dict) -> int | None:
    out = run.get("output") or {}
    return parse_run_id(
        "\n".join(
            (
                str(run.get("details_url") or ""),
                str(run.get("html_url") or ""),
                str(out.get("summary") or ""),
                str(run.get("summary") or ""),
            )
        )
    )


def check_to_record(run: dict, workflow_run: dict | None, sha: str) -> dict:
    out = run.get("output") or {}
    wr = workflow_run or {}
    return {
        "id": run.get("id"),
        "name": run.get("name"),
        "head_sha": run.get("head_sha") or sha,
        "conclusion": run.get("conclusion"),
        "external_id": run.get("external_id") or "",
        "title": out.get("title") or run.get("title") or "",
        "summary": out.get("summary") or run.get("summary") or "",
        "event": wr.get("event") or "",
        "workflow_path": wr.get("path") or "",
    }


def _blob(record: dict) -> str:
    parts = [
        record.get("external_id") or "",
        record.get("title") or "",
        record.get("summary") or "",
        record.get("head_sha") or "",
    ]
    return " ".join(parts)


def is_valid_source(record: dict, expected_sha: str) -> bool:
    if not expected_sha:
        return False
    if (record.get("name") or "") != REVIEW_NAME:
        return False
    if (record.get("head_sha") or "") != expected_sha:
        return False
    if record.get("event") not in ALLOWED_EVENTS:
        return False
    path = (record.get("workflow_path") or "").replace("\\", "/")
    if not path.endswith(RECORD_WORKFLOW):
        return False
    if expected_sha not in _blob(record):
        return False
    return True


def verdict_of(record: dict | None, expected_sha: str) -> str | None:
    if not record or not is_valid_source(record, expected_sha):
        return None
    text = f"{record.get('title') or ''} {record.get('summary') or ''}"
    conclusion = record.get("conclusion")
    has_pass, has_changes = PASS in text, CHANGES in text
    if has_pass and has_changes:
        return None
    if conclusion == "success" and has_pass:
        return PASS
    if conclusion == "failure" and has_changes:
        return CHANGES
    return None


def pick_latest_valid(records: list[dict], expected_sha: str) -> dict | None:
    valid = [r for r in records if verdict_of(r, expected_sha)]
    if not valid:
        return None
    return max(valid, key=lambda r: r.get("id") or 0)


def waiting_for_review(result: dict) -> bool:
    """CI green but no independent-review record yet — not a correction."""
    return (
        not result.get("ok")
        and list(result.get("missing") or []) == [REVIEW_NAME]
        and not result.get("failed")
        and not result.get("no_evidence")
    )


def counts_as_correction(result: dict) -> bool:
    return not result.get("ok") and not waiting_for_review(result)


def gate_exit_code(result: dict) -> int:
    """Waiting for independent-review is not a job failure."""
    if result.get("ok") or waiting_for_review(result):
        return 0
    return 1
