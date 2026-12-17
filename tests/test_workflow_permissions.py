#!/usr/bin/env python3
"""Policy workflows: record path can dispatch; verify-main stays read-only."""

from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows"


def job_permissions(path: Path, job: str) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    in_job = False
    in_perms = False
    perms: dict[str, str] = {}
    job_re = re.compile(rf"^  {re.escape(job)}:\s*$")
    for line in lines:
        if job_re.match(line):
            in_job = True
            continue
        if in_job and re.match(r"^  [A-Za-z0-9_-]+:\s*$", line):
            break
        if in_job and re.match(r"^    permissions:\s*$", line):
            in_perms = True
            continue
        if in_perms:
            match = re.match(r"^      ([a-z-]+):\s*(\w+)\s*$", line)
            if match:
                perms[match.group(1)] = match.group(2)
                continue
            if line.startswith("    ") and not line.startswith("      "):
                in_perms = False
    return perms


class WorkflowPermissions(unittest.TestCase):
    def test_record_path_has_actions_write(self) -> None:
        perms = job_permissions(WF / "record-independent-review.yml", "record")
        self.assertEqual(perms.get("actions"), "write")

    def test_wake_behind_has_write_and_verify_main_stays_read(self) -> None:
        verify = job_permissions(WF / "post-merge-verify.yml", "verify-main")
        wake = job_permissions(WF / "post-merge-verify.yml", "wake-behind")
        self.assertEqual(verify.get("contents"), "read")
        self.assertNotEqual(verify.get("actions"), "write")
        self.assertEqual(wake.get("contents"), "write")
        self.assertEqual(wake.get("pull-requests"), "write")
        self.assertEqual(wake.get("actions"), "write")
        self.assertNotIn("checks", wake)


if __name__ == "__main__":
    unittest.main()
