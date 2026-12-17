#!/usr/bin/env python3
"""Merge gate: CI + mechanical-check + external independent-review on this SHA."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from review_record import (  # noqa: E402
    PASS,
    REVIEW_NAME,
    parse_run_id,
    pick_latest_valid,
    verdict_of,
)

CI_CHECKS = ("tests", "mechanical-check")
MAX_ROUNDS = 3
STALL_LABEL = "gate-stalled"
STATE_MARKER = "<!-- keith-ops-gate-state:v1 -->"
POLICY_PATHS = {
    ".github/workflows/merge-gate.yml",
    ".github/workflows/record-independent-review.yml",
    ".github/workflows/post-merge-verify.yml",
}


def evaluate_ci(latest_by_name: dict) -> dict:
    missing, failed, no_evidence, passed = [], [], [], []
    skip = {"skipped", "cancelled", "neutral", "stale", None}
    for name in CI_CHECKS:
        run = latest_by_name.get(name)
        if not run:
            missing.append(name)
            continue
        status, conclusion = run.get("status"), run.get("conclusion")
        if status != "completed" or not run.get("started_at") or not run.get("completed_at"):
            no_evidence.append(name)
        elif conclusion == "success":
            passed.append(name)
        elif conclusion in skip:
            no_evidence.append(name)
        else:
            failed.append(name)
    return {"missing": missing, "failed": failed, "no_evidence": no_evidence, "passed": passed}


def evaluate_gate(ci_latest: dict, review_record: dict | None, expected_sha: str) -> dict:
    result = evaluate_ci(ci_latest)
    verdict = verdict_of(review_record, expected_sha) if review_record else None
    if verdict == PASS:
        result["passed"].append(REVIEW_NAME)
    elif verdict == "要改":
        result["failed"].append(REVIEW_NAME)
    else:
        result["missing"].append(REVIEW_NAME)
    result["ok"] = not (result["missing"] or result["failed"] or result["no_evidence"])
    result["review_verdict"] = verdict
    return result


def failure_items(result: dict) -> list[str]:
    items = [f"{n}（沒有紀錄）" for n in result["missing"]]
    items += [f"{n}（沒有運行證據）" for n in result["no_evidence"]]
    items += [f"{n}（未通過）" for n in result["failed"]]
    return items


class GitHub:
    def __init__(self, token: str, repo: str) -> None:
        self.token, self.repo = token, repo

    def _request(self, method: str, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f"https://api.github.com{path}", data=data, method=method)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("Authorization", f"Bearer {self.token}")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                raw = resp.read().decode()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as exc:
            raise RuntimeError(f"{method} {path} → {exc.code}: {exc.read().decode()}") from exc

    def check_runs(self, sha: str) -> list[dict]:
        return self._request("GET", f"/repos/{self.repo}/commits/{sha}/check-runs?per_page=100").get("check_runs") or []

    def workflow_run(self, run_id: int) -> dict:
        return self._request("GET", f"/repos/{self.repo}/actions/runs/{run_id}")

    def pr_files(self, number: int) -> list[str]:
        return [i["filename"] for i in self._request("GET", f"/repos/{self.repo}/pulls/{number}/files?per_page=100")]

    def comments(self, number: int) -> list[dict]:
        return self._request("GET", f"/repos/{self.repo}/issues/{number}/comments?per_page=100")

    def create_comment(self, number: int, body: str) -> None:
        self._request("POST", f"/repos/{self.repo}/issues/{number}/comments", {"body": body})

    def update_comment(self, comment_id: int, body: str) -> None:
        self._request("PATCH", f"/repos/{self.repo}/issues/comments/{comment_id}", {"body": body})

    def add_label(self, number: int, name: str) -> None:
        try:
            self._request("POST", f"/repos/{self.repo}/issues/{number}/labels", {"labels": [name]})
        except RuntimeError as exc:
            print(f"無法加上 label {name}: {exc}", file=sys.stderr)

    def get_pr(self, number: int) -> dict:
        return self._request("GET", f"/repos/{self.repo}/pulls/{number}")


def latest_ci(runs: list[dict]) -> dict:
    latest: dict[str, dict] = {}
    for run in runs:
        name = run.get("name")
        if name in CI_CHECKS and (name not in latest or (run.get("id") or 0) >= (latest[name].get("id") or 0)):
            latest[name] = run
    return latest


def wait_for_ci(gh: GitHub, sha: str, timeout: int = 900) -> dict:
    deadline = time.time() + timeout
    last: dict = {}
    while time.time() < deadline:
        last = latest_ci(gh.check_runs(sha))
        pending = [n for n in CI_CHECKS if n not in last or last[n].get("status") != "completed"]
        if not pending:
            return last
        print(f"等待檢查完成：{', '.join(pending)}")
        time.sleep(15)
    return last


def load_review_records(gh: GitHub, sha: str) -> list[dict]:
    records = []
    for run in gh.check_runs(sha):
        if run.get("name") != REVIEW_NAME:
            continue
        event, path, run_id = "", "", parse_run_id(
            f"{run.get('details_url') or ''} {run.get('html_url') or ''}"
        )
        if run_id:
            try:
                wr = gh.workflow_run(run_id)
                event, path = wr.get("event") or "", wr.get("path") or ""
            except RuntimeError as exc:
                print(f"讀 workflow run {run_id} 失敗：{exc}", file=sys.stderr)
        out = run.get("output") or {}
        records.append({
            "id": run.get("id"), "name": run.get("name"),
            "head_sha": run.get("head_sha") or sha, "conclusion": run.get("conclusion"),
            "external_id": run.get("external_id") or "",
            "title": out.get("title") or "", "summary": out.get("summary") or "",
            "event": event, "workflow_path": path,
        })
    return records


def load_state(comments: list[dict]) -> tuple[dict | None, dict]:
    empty = {"rounds": 0, "failed_shas": []}
    for comment in comments:
        body = comment.get("body") or ""
        if STATE_MARKER not in body:
            continue
        try:
            blob = body.split(STATE_MARKER, 1)[1].split("```json", 1)[1]
            return comment, json.loads(blob.split("```", 1)[0])
        except (IndexError, json.JSONDecodeError):
            return comment, empty
    return None, empty


def record_failure(gh: GitHub, number: int, sha: str, result: dict) -> tuple[int, bool]:
    comment, state = load_state(gh.comments(number))
    failed_shas = list(state.get("failed_shas") or [])
    if sha not in failed_shas:
        failed_shas.append(sha)
    rounds = len(failed_shas)
    stalled = rounds > MAX_ROUNDS
    items = failure_items(result)
    state = {
        "rounds": rounds,
        "failed_shas": failed_shas,
        "stalled": stalled,
        "last_sha": sha,
        "last_items": items,
    }
    stall_line = (
        f"- 已標 `{STALL_LABEL}`，停止自動合併。交總調度核對，不請 Keith 看 PR。"
        if stalled
        else f"- 再失敗超過 {MAX_ROUNDS} 輪會停線。"
    )
    body = (
        f"{STATE_MARKER}\n\n閘門失敗，未合併。\n"
        f"- 失敗項目：{'、'.join(items) if items else '未知'}\n"
        f"- 已修正輪數：{rounds}/{MAX_ROUNDS}（每個失敗的 head SHA 計一輪）\n"
        f"{stall_line}\n\n```json\n{json.dumps(state, ensure_ascii=False, indent=2)}\n```"
    )
    if comment:
        gh.update_comment(comment["id"], body)
    else:
        gh.create_comment(number, body)
    if stalled:
        gh.add_label(number, STALL_LABEL)
    return rounds, stalled


def touches_policy(files: list[str]) -> bool:
    return any(path in POLICY_PATHS for path in files)


def try_auto_merge(number: int) -> tuple[bool, str]:
    result = subprocess.run(
        ["gh", "pr", "merge", str(number), "--squash", "--auto"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0, ((result.stdout or "") + (result.stderr or "")).strip()


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    number = int(os.environ.get("PR_NUMBER") or "0")
    sha = os.environ.get("HEAD_SHA") or ""
    if not token or not repo or not number or not sha:
        print("FAIL 缺少 GITHUB_TOKEN / GITHUB_REPOSITORY / PR_NUMBER / HEAD_SHA")
        return 2

    gh = GitHub(token, repo)
    pr = gh.get_pr(number)
    if pr.get("draft"):
        print("SKIP draft PR，不自動合併（亦不會處理 #1/#2 這類 draft）")
        return 0
    if pr.get("state") != "open":
        print("SKIP PR 不是 open")
        return 0

    labels = [item.get("name") for item in pr.get("labels") or []]
    ci = wait_for_ci(gh, sha)
    review = pick_latest_valid(load_review_records(gh, sha), sha)
    result = evaluate_gate(ci, review, sha)
    print(json.dumps(result, ensure_ascii=False, indent=2))

    if STALL_LABEL in labels:
        print(f"SKIP 已有 {STALL_LABEL}，停止自動合併")
        return 0
    if not result["ok"]:
        rounds, stalled = record_failure(gh, number, sha, result)
        print(f"閘門未過。已修正輪數 {rounds}/{MAX_ROUNDS} stalled={stalled}")
        return 1
    if touches_policy(gh.pr_files(number)):
        gh.create_comment(
            number,
            "三項檢查已通過，但本 PR 改了閘門政策檔"
            "（merge-gate / record-independent-review / post-merge-verify），"
            "不自動合併。交總調度核對，不請 Keith 看 PR。",
        )
        print("SKIP 政策檔變更，不自動合併")
        return 0

    ok, output = try_auto_merge(number)
    if ok:
        gh.create_comment(
            number,
            f"閘門全過（本 head `{sha[:12]}` 有獨立審查「通過」紀錄），已開啟 squash 自動合併。",
        )
        print("PASS 已開啟 auto-merge")
        return 0
    gh.create_comment(
        number,
        "閘門全過，但無法開啟自動合併。repo 設定交總調度處理（本次不改）：\n"
        "1. Settings → General → Allow auto-merge\n"
        "2. 保護 `main`，必填 `tests`、`mechanical-check`、`independent-review`\n\n"
        f"```\n{output[:1500]}\n```",
    )
    print("閘門邏輯通過，但 auto-merge 未生效（缺 repo 設定）")
    print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
