#!/usr/bin/env python3
"""Revert the commit that landed on main and leave a record on the PR."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def revert_branch_name(sha: str) -> str:
    return f"gate-revert-{(sha or '')[:8]}"


def should_skip_rollback(subject: str, revert_exists: bool) -> bool:
    subj = subject or ""
    if subj.startswith("Revert ") or "gate-revert-" in subj:
        return True
    return bool(revert_exists)


def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=check,
    )


def parent_count(sha: str) -> int:
    out = _git("rev-list", "--parents", "-n", "1", sha).stdout.strip()
    return max(len(out.split()) - 1, 0)


def api(token: str, method: str, path: str, body: dict | None = None):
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
        detail = exc.read().decode()
        raise RuntimeError(f"{method} {path} → {exc.code}: {detail}") from exc


def associated_pr(token: str, repo: str, sha: str) -> int | None:
    try:
        payload = api(token, "GET", f"/repos/{repo}/commits/{sha}/pulls")
    except RuntimeError as exc:
        print(f"找不到關聯 PR：{exc}")
        return None
    if isinstance(payload, list) and payload:
        return payload[0].get("number")
    return None


def _notify_pr(token: str, repo: str, sha: str, body: str) -> None:
    print(body)
    number = associated_pr(token, repo, sha)
    if not number:
        return
    try:
        api(token, "POST", f"/repos/{repo}/issues/{number}/comments", {"body": body})
    except RuntimeError as exc:
        print(f"留言失敗：{exc}")


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    sha = os.environ.get("GITHUB_SHA") or _git("rev-parse", "HEAD").stdout.strip()
    reason = os.environ.get("ROLLBACK_REASON") or "main 合併後核對失敗"
    if not token or not repo:
        print("FAIL 缺少 GITHUB_TOKEN 或 GITHUB_REPOSITORY")
        return 2

    subject = _git("log", "-1", "--format=%s", sha).stdout.strip()
    owner = repo.split("/", 1)[0]
    branch = revert_branch_name(sha)
    revert_exists = False
    try:
        pulls = api(
            token,
            "GET",
            f"/repos/{repo}/pulls?state=open&head={owner}:{branch}&per_page=5",
        )
        revert_exists = bool(isinstance(pulls, list) and pulls)
    except RuntimeError as exc:
        print(f"查 revert PR 失敗：{exc}")
    if should_skip_rollback(subject, revert_exists):
        print("SKIP 已回退或已有尚未關閉的 gate-revert PR，不再重複 revert（開 PR 不算自動回退完成）")
        return 0

    _git("config", "user.name", "keith-ops-merge-gate")
    _git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")

    parents = parent_count(sha)
    revert_args = ["revert", "--no-edit"]
    if parents > 1:
        revert_args.extend(["-m", "1"])
    revert_args.append(sha)
    revert = _git(*revert_args, check=False)
    if revert.returncode != 0:
        print(revert.stdout)
        print(revert.stderr)
        fail_body = (
            f"合併後核對失敗，但 git revert 本身失敗，沒有推送，沒有 revert PR。\n"
            f"- 被核對的提交：`{sha}`\n"
            f"- 原因：{reason}\n"
            "- 下一次核對會再試回退。交總調度，不請 Keith 看 PR。\n"
            "- 沒有刪除資料。\n"
        )
        _notify_pr(token, repo, sha, fail_body)
        print("FAIL git revert 失敗，沒有推送，沒有刪資料")
        return 1

    push = _git("push", "origin", "HEAD:main", check=False)
    pushed = push.returncode == 0
    revert_pr = None
    if not pushed:
        print(push.stdout)
        print(push.stderr)
        print("無法直接推 main（多半是分支保護）。開 revert PR 並不算自動回退完成。")
        branch = revert_branch_name(sha)
        _git("branch", "-M", branch, check=False)
        branch_push = _git("push", "-u", "-f", "origin", f"HEAD:refs/heads/{branch}", check=False)
        if branch_push.returncode == 0:
            created = subprocess.run(
                [
                    "gh",
                    "pr",
                    "create",
                    "--base",
                    "main",
                    "--head",
                    branch,
                    "--title",
                    f"Revert {sha[:8]} (merge-gate rollback)",
                    "--body",
                    f"main 合併後核對失敗，自動開 PR 回復 `{sha}`。\n\n"
                    f"原因：{reason}\n\n"
                    "此 PR 不算回退已完成。交總調度對本 head SHA 寫入 "
                    "`independent-review`（通過）後走閘門自動合併；不請 Keith 看 PR。\n",
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
                check=False,
            )
            revert_pr = (created.stdout or created.stderr or "").strip()
            print(revert_pr)
        else:
            print(branch_push.stderr)

    retry_note = ""
    if not pushed and revert_pr:
        retry_note = "（已開 PR **不算**自動回退完成，交總調度核對該 PR 的 head SHA）"
    elif not pushed:
        retry_note = "；沒有可用的 revert PR，下一次核對會再試。交總調度，不請 Keith 看 PR。"
    body = (
        f"合併後核對失敗，已嘗試回復到合併前的提交。\n"
        f"- 被核對的提交：`{sha}`\n"
        f"- 原因：{reason}\n"
        f"- 直接推 main：{'成功（自動回退完成）' if pushed else '失敗'}\n"
        f"- revert PR：{revert_pr or '無'}{retry_note}\n"
        f"- 沒有刪除資料。不請 Keith 看 PR。\n"
    )
    _notify_pr(token, repo, sha, body)
    return 0 if pushed else 1


if __name__ == "__main__":
    sys.exit(main())
