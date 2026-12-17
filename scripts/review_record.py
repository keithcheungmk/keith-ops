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
RUN_ID_RE = re.compile(r"/actions/runs/(\d+)")


def parse_run_id(html_url: str | None) -> int | None:
    match = RUN_ID_RE.search(html_url or "")
    return int(match.group(1)) if match else None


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
