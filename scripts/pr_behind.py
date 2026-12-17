#!/usr/bin/env python3
"""Strict branch protection: behind PRs cannot auto-merge until updated."""

from __future__ import annotations

import time

BEHIND = "behind"
CI_CHECK_NAMES = ("tests", "mechanical-check")


def is_behind(pr: dict) -> bool:
    return (pr.get("mergeable_state") or "") == BEHIND


def is_same_repo(pr: dict) -> bool:
    head_full = ((pr.get("head") or {}).get("repo") or {}).get("full_name") or ""
    base_full = ((pr.get("base") or {}).get("repo") or {}).get("full_name") or ""
    if head_full and base_full:
        return head_full == base_full
    return True


def should_wake_behind(pr: dict) -> bool:
    """Schedule: same-repo, open, non-draft, mergeable_state=behind."""
    if pr.get("draft") or (pr.get("state") or "") != "open":
        return False
    if not is_behind(pr) or not is_same_repo(pr):
        return False
    return True


def should_update_behind(pr: dict, gate_ok: bool, waiting: bool) -> bool:
    """Merge-gate: update when behind and we would otherwise wait or auto-merge.

    After update the head SHA changes; old independent-review must not count.
    """
    if not should_wake_behind(pr):
        return False
    return bool(gate_ok or waiting)


def select_behind_prs(pulls: list[dict]) -> list[dict]:
    return [p for p in pulls if should_wake_behind(p)]


def _ci_rank(run: dict) -> tuple[int, int]:
    """Prefer any completed run over in-progress (waiting-approval synchronize)."""
    return (1 if run.get("status") == "completed" else 0, run.get("id") or 0)


def latest_ci(runs: list[dict], names: tuple[str, ...] = CI_CHECK_NAMES) -> dict:
    latest: dict[str, dict] = {}
    for run in runs:
        name = run.get("name")
        if name in names and (name not in latest or _ci_rank(run) >= _ci_rank(latest[name])):
            latest[name] = run
    return latest


def wait_new_head(gh, number: int, old_sha: str, tries: int = 15, sleep_fn=time.sleep) -> dict:
    fresh: dict = {}
    for _ in range(tries):
        fresh = gh.get_pr(number)
        new = ((fresh.get("head") or {}).get("sha") or "")
        if new and new != old_sha:
            return fresh
        sleep_fn(2)
    return fresh or gh.get_pr(number)


def dispatch_required_checks(gh, pr: dict) -> None:
    """workflow_dispatch tests and mechanical-check on the PR branch (new SHA).

    GITHUB_TOKEN update-branch does not run pull_request jobs; workflow_dispatch does.
    Check names stay tests / mechanical-check and attach to the dispatched ref SHA.
    """
    branch = (pr.get("head") or {}).get("ref") or ""
    base_sha = (pr.get("base") or {}).get("sha") or ""
    if not branch:
        raise RuntimeError("PR 沒有 head.ref，無法 workflow_dispatch")
    _dispatch(gh, "tests.yml", branch)
    inputs = {"base_sha": base_sha} if base_sha else None
    _dispatch(gh, "mechanical-check.yml", branch, inputs)


def _dispatch(gh, workflow: str, ref: str, inputs: dict | None = None) -> None:
    if hasattr(gh, "dispatch_workflow"):
        gh.dispatch_workflow(workflow, ref, inputs)
        return
    body: dict = {"ref": ref}
    if inputs:
        body["inputs"] = {k: str(v) for k, v in inputs.items() if v}
    gh._request("POST", f"/repos/{gh.repo}/actions/workflows/{workflow}/dispatches", body)


def update_and_dispatch(gh, number: int, sha: str, sleep_fn=time.sleep) -> None:
    """update-branch, wait for new head, workflow_dispatch tests / mechanical-check."""
    try:
        gh.update_branch(number, sha)
    except RuntimeError as exc:
        gh.create_comment(number, behind_notice(sha, False, detail=str(exc)))
        print(f"UPDATE FAIL #{number}: {exc}")
        return
    fresh = wait_new_head(gh, number, sha, sleep_fn=sleep_fn)
    new_sha = (fresh.get("head") or {}).get("sha") or ""
    detail = ""
    dispatched = ""
    if new_sha and new_sha != sha:
        try:
            dispatch_required_checks(gh, fresh)
            dispatched = new_sha
            print(f"DISPATCH tests+mechanical-check #{number} {new_sha[:12]}")
        except RuntimeError as exc:
            detail = str(exc)
            print(f"DISPATCH FAIL #{number}: {exc}")
    else:
        detail = "更新後 head SHA 未變，無法 dispatch 必要檢查"
        print(f"UPDATE #{number} head SHA 未變")
    gh.create_comment(number, behind_notice(sha, True, detail=detail, new_sha=dispatched))
    print(f"UPDATED #{number} from main; old review {sha[:12]} invalid")


def update_if_behind(gh, number: int, sha: str, result: dict, waiting_fn, sleep_fn=time.sleep) -> bool:
    waiting = waiting_fn(result)
    if not (result.get("ok") or waiting):
        return False
    fresh = gh.get_pr(number)
    if not should_update_behind(fresh, result.get("ok"), waiting):
        return False
    update_and_dispatch(gh, number, sha, sleep_fn=sleep_fn)
    return True


def wake_behind_prs(gh, pulls: list[dict] | None = None, sleep_fn=time.sleep) -> list[int]:
    """Used by post-merge-verify schedule: wake same-repo behind non-draft PRs."""
    summaries = pulls if pulls is not None else gh.list_open_pulls()
    woke: list[int] = []
    for summary in summaries:
        number = int(summary.get("number") or 0)
        if not number:
            continue
        if summary.get("draft"):
            print(f"SKIP #{number} draft")
            continue
        pr = gh.get_pr(number)
        if not should_wake_behind(pr):
            print(f"SKIP #{number} not same-repo behind open")
            continue
        sha = ((pr.get("head") or {}).get("sha") or "")
        update_and_dispatch(gh, number, sha, sleep_fn=sleep_fn)
        woke.append(number)
    return woke


def behind_notice(old_sha: str, updated: bool, detail: str = "", new_sha: str = "") -> str:
    short = (old_sha or "")[:12]
    if not updated:
        extra = f"\n```\n{(detail or '未知')[:1500]}\n```" if detail else ""
        return (
            f"分支落後 main，自動更新失敗。交總調度更新分支，不請 Keith 看 PR。\n"
            f"- 舊 head `{short}` 的獨立審查在更新後不算。"
            f"{extra}"
        )
    new = (new_sha or "")[:12]
    if new:
        extra = (
            f"- 已對新 head `{new}` 用 workflow_dispatch 啟動 `tests`、`mechanical-check`"
            "（GITHUB_TOKEN 的 synchronize 不會跑完這些檢查）。\n"
        )
    else:
        extra = f"- 未能在新 head 啟動必要檢查。交總調度，不請 Keith。\n"
        if detail:
            extra += f"```\n{detail[:1500]}\n```\n"
    return (
        f"分支落後 main（strict 保護會停在 BEHIND）。已自動更新分支，不請 Keith。\n"
        f"- 舊 head `{short}` 的獨立審查**不算**。\n"
        f"{extra}"
        "- 請總調度對**新** head SHA 寫入 `independent-review`（通過）後才可自動合併。"
    )
