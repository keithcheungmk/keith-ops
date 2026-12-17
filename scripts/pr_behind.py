#!/usr/bin/env python3
"""Strict branch protection: behind PRs cannot auto-merge until updated."""

from __future__ import annotations

BEHIND = "behind"


def is_behind(pr: dict) -> bool:
    return (pr.get("mergeable_state") or "") == BEHIND


def should_update_behind(pr: dict, gate_ok: bool, waiting: bool) -> bool:
    """Update from main when behind and we would otherwise wait or auto-merge.

    After update the head SHA changes; old independent-review must not count.
    """
    if pr.get("draft") or (pr.get("state") or "") != "open":
        return False
    if not is_behind(pr):
        return False
    return bool(gate_ok or waiting)


def update_if_behind(gh, number: int, sha: str, result: dict, waiting_fn) -> bool:
    waiting = waiting_fn(result)
    if not (result.get("ok") or waiting):
        return False
    fresh = gh.get_pr(number)
    if not should_update_behind(fresh, result.get("ok"), waiting):
        return False
    try:
        gh.update_branch(number, sha)
        gh.create_comment(number, behind_notice(sha, True))
        print(f"UPDATED #{number} from main; old review {sha[:12]} invalid")
    except RuntimeError as exc:
        gh.create_comment(number, behind_notice(sha, False, str(exc)))
        print(f"UPDATE FAIL #{number}: {exc}")
    return True


def behind_notice(old_sha: str, updated: bool, detail: str = "") -> str:
    short = (old_sha or "")[:12]
    if updated:
        return (
            f"分支落後 main（strict 保護會停在 BEHIND）。已自動更新分支，不請 Keith。\n"
            f"- 舊 head `{short}` 的獨立審查**不算**。\n"
            "- 請總調度對**新** head SHA 寫入 `independent-review`（通過）後才可自動合併。"
        )
    extra = f"\n```\n{(detail or '未知')[:1500]}\n```" if detail else ""
    return (
        f"分支落後 main，自動更新失敗。交總調度更新分支，不請 Keith 看 PR。\n"
        f"- 舊 head `{short}` 的獨立審查在更新後不算。"
        f"{extra}"
    )
