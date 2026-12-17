#!/usr/bin/env python3
"""mechanical-check must get a diff base when dispatch has no pull_request.base.sha."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from mechanical_check import resolve_base_sha  # noqa: E402


class BaseSha(unittest.TestCase):
    def test_explicit_base_wins(self) -> None:
        self.assertEqual(resolve_base_sha("abc123", "origin/main"), "abc123")

    def test_empty_or_zero_falls_back(self) -> None:
        self.assertEqual(resolve_base_sha("", "deadbeef"), "deadbeef")
        self.assertEqual(resolve_base_sha("0" * 40, "deadbeef"), "deadbeef")
        self.assertIsNone(resolve_base_sha("", None))
        self.assertIsNone(resolve_base_sha(None, None))


if __name__ == "__main__":
    unittest.main()
