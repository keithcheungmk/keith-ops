#!/usr/bin/env python3
"""Write an independent-review check run onto a given SHA.

Must be run from record-independent-review.yml via repository_dispatch
or workflow_dispatch — not from the coding PR workflow.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from review_record import CHANGES, PASS, REVIEW_NAME  # noqa: E402


def _request(token: str, method: str, path: str, body: dict | None = None):
    url = f"https://api.github.com{path}"
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("Authorization", f"Bearer {token}")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"{method} {path} → {exc.code}: {exc.read().decode()}") from exc


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    sha = (os.environ.get("SHA") or "").strip()
    verdict = (os.environ.get("VERDICT") or "").strip()
    note = (os.environ.get("NOTE") or "").strip()
    event = os.environ.get("EVENT_NAME") or os.environ.get("GITHUB_EVENT_NAME") or ""
    if not token or not repo or not sha or not verdict:
        print("FAIL 缺少 GITHUB_TOKEN / GITHUB_REPOSITORY / SHA / VERDICT")
        return 2
    if len(sha) < 40 or any(c not in "0123456789abcdefABCDEF" for c in sha):
        print(f"FAIL SHA 不是完整 git SHA：{sha}")
        return 2
    if verdict not in {PASS, CHANGES}:
        print(f"FAIL verdict 只能是 {PASS} 或 {CHANGES}，收到：{verdict}")
        return 2
    if event not in {"repository_dispatch", "workflow_dispatch"}:
        print(f"FAIL 拒絕在 {event} 寫入獨立審查（只接受 dispatch）")
        return 2

    conclusion = "success" if verdict == PASS else "failure"
    run_id = os.environ.get("GITHUB_RUN_ID") or ""
    server = os.environ.get("GITHUB_SERVER_URL") or "https://github.com"
    details = f"{server}/{repo}/actions/runs/{run_id}" if run_id else ""
    summary = "\n".join(
        [
            f"獨立審查結論：{verdict}",
            f"head_sha: {sha}",
            "source: record-independent-review",
            f"event: {event}",
            f"run_id: {run_id}",
            f"note: {note or '（無）'}",
            "",
            "此紀錄由與寫碼分開的 dispatch 寫入。舊 SHA 的通過不算。",
        ]
    )
    payload = {
        "name": REVIEW_NAME,
        "head_sha": sha,
        "status": "completed",
        "conclusion": conclusion,
        "external_id": sha,
        "output": {"title": verdict, "summary": summary},
    }
    if details:
        payload["details_url"] = details
    created = _request(token, "POST", f"/repos/{repo}/check-runs", payload)
    print(json.dumps({"id": created.get("id"), "html_url": created.get("html_url")}, indent=2))
    _request(
        token,
        "POST",
        f"/repos/{repo}/statuses/{sha}",
        {
            "state": "success" if verdict == PASS else "failure",
            "context": REVIEW_NAME,
            "description": verdict[:140],
            "target_url": created.get("html_url") or "",
        },
    )
    print(f"PASS 已在 {sha} 寫入 {REVIEW_NAME}={verdict}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
