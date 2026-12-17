#!/usr/bin/env python3
"""Design checker: complete sample passes, missing-fields sample fails."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_design.py"
COMPLETE = ROOT / "docs" / "design" / "samples" / "complete.md"
MISSING = ROOT / "docs" / "design" / "samples" / "missing-fields.md"


def _run(path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class CheckDesignSamples(unittest.TestCase):
    def test_complete_sample_passes(self) -> None:
        result = _run(COMPLETE)
        self.assertEqual(
            result.returncode,
            0,
            msg=f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}",
        )
        self.assertIn("PASS", result.stdout)

    def test_missing_fields_sample_fails(self) -> None:
        result = _run(MISSING)
        self.assertNotEqual(result.returncode, 0)
        combined = result.stdout + result.stderr
        self.assertIn("FAIL", combined)
        self.assertIn("風險", combined)
        self.assertIn("需 Keith 決定的項目", combined)


if __name__ == "__main__":
    unittest.main()
