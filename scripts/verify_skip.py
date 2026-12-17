#!/usr/bin/env python3
"""Decide whether this main SHA still needs post-merge verify/rollback."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERIFY_NAME = "verify-main"
ROLLBACK_NAME = "rollback"
SKIP_VERIFIED = "skip_verified"
SKIP_ROLLED_BACK = "skip_rolled_back"
VERIFY = "verify"


def latest_completed(runs: list[dict], name: str) -> dict | None:
    done = [
        r
        for r in runs
        if (r.get("name") or "") == name and r.get("status") == "completed"
    ]
    if not done:
        return None
    return max(done, key=lambda r: r.get("id") or 0)


def decide(subject: str, runs: list[dict], revert_pr_open: bool = False) -> str:
    """skip_verified | skip_rolled_back | verify.

    In-progress checks (including this job) do not count. A successful
    verify-main on this SHA means do not re-run or roll back. Skip retry
    only when rollback actually landed on main (check success) or an
    open gate-revert PR already exists. A failed rollback without a
    usable revert PR must retry. Opening a revert PR is not automated
    rollback complete.
    """
    subj = subject or ""
    if subj.startswith("Revert ") or "gate-revert-" in subj:
        return SKIP_VERIFIED
    verify = latest_completed(runs, VERIFY_NAME)
    rollback = latest_completed(runs, ROLLBACK_NAME)
    if verify and verify.get("conclusion") == "success":
        return SKIP_VERIFIED
    if rollback and rollback.get("conclusion") == "success":
        return SKIP_ROLLED_BACK
    if revert_pr_open:
        return SKIP_ROLLED_BACK
    return VERIFY


def _git_subject() -> str:
    return subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _check_runs(token: str, repo: str, sha: str) -> list[dict]:
    url = f"https://api.github.com/repos/{repo}/commits/{sha}/check-runs?per_page=100"
    req = urllib.request.Request(url, method="GET")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(req) as resp:
            payload = json.loads(resp.read().decode() or "{}")
    except urllib.error.HTTPError as exc:
        print(f"讀 check runs 失敗：{exc.code}", file=sys.stderr)
        return []
    return payload.get("check_runs") or []


def _write_output(skip: bool, decision: str) -> None:
    line = f"skip={'true' if skip else 'false'}\ndecision={decision}\n"
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line)
    print(line.strip())


def _open_gate_revert(token: str, repo: str, sha: str) -> bool:
    owner = repo.split("/", 1)[0]
    branch = f"gate-revert-{(sha or '')[:8]}"
    url = (
        f"https://api.github.com/repos/{repo}/pulls?state=open"
        f"&head={owner}:{branch}&per_page=5"
    )
    req = urllib.request.Request(url, method="GET")
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    try:
        with urllib.request.urlopen(req) as resp:
            payload = json.loads(resp.read().decode() or "[]")
    except urllib.error.HTTPError as exc:
        print(f"查 gate-revert PR 失敗：{exc.code}", file=sys.stderr)
        return False
    return bool(isinstance(payload, list) and payload)


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    sha = os.environ.get("GITHUB_SHA") or ""
    subject = _git_subject()
    runs = _check_runs(token, repo, sha) if token and repo and sha else []
    revert_open = _open_gate_revert(token, repo, sha) if token and repo and sha else False
    decision = decide(subject, runs, revert_open)
    print(
        f"decision={decision} sha={sha[:12] if sha else ''} "
        f"subject={subject!r} revert_pr_open={revert_open}"
    )
    if decision == VERIFY and latest_completed(runs, ROLLBACK_NAME):
        print(
            "上次 rollback 失敗且沒有尚未關閉的 gate-revert PR。"
            "交總調度：本次再試回退，不請 Keith 看 PR。"
        )
    _write_output(decision != VERIFY, decision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
