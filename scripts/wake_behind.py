#!/usr/bin/env python3
"""After verifying main: update behind non-draft PRs and dispatch required checks."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from merge_gate import GitHub  # noqa: E402
from pr_behind import wake_behind_prs  # noqa: E402


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or ""
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    if not token or not repo:
        print("FAIL 缺少 GITHUB_TOKEN / GITHUB_REPOSITORY")
        return 2
    woke = wake_behind_prs(GitHub(token, repo))
    print(f"woke={woke}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
