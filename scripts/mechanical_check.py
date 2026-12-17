#!/usr/bin/env python3
"""Minimal mechanical check: changed files, required docs, design fields."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from check_design import check_design  # noqa: E402

ROOT = _SCRIPTS.parent
SKIP_DESIGN = {
    ROOT / "docs/design/TEMPLATE.md",
    ROOT / "docs/design/samples/missing-fields.md",
}

GATE_TOUCH_PREFIXES = (
    ".github/workflows/",
    "scripts/",
    "docs/merge-gate.md",
)


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} failed")
    return result.stdout


def _usable_sha(value: str | None) -> str | None:
    if not value or set(value) <= {"0"}:
        return None
    return value


def changed_files(base_sha: str | None) -> list[str]:
    base_sha = _usable_sha(base_sha)
    if not base_sha:
        out = _git("ls-files")
        return [ln for ln in out.splitlines() if ln]
    for args in (
        ["diff", "--name-only", f"{base_sha}...HEAD"],
        ["diff", "--name-only", base_sha, "HEAD"],
    ):
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            return [ln for ln in result.stdout.splitlines() if ln]
    raise RuntimeError(f"無法對 {base_sha} 做 git diff")


def _design_files(paths: list[Path]) -> list[Path]:
    found: list[Path] = []
    for path in paths:
        if path.suffix.lower() != ".md":
            continue
        try:
            path.relative_to(ROOT / "docs" / "design")
        except ValueError:
            continue
        if path.resolve() in {p.resolve() for p in SKIP_DESIGN}:
            continue
        if path.is_file():
            found.append(path)
    return found


def check(paths: list[str]) -> list[str]:
    errors: list[str] = []
    print("變更檔案：" if paths else "沒有偵測到 diff，改為檢查工作區檔案清單。")
    for rel in paths:
        print(f"  - {rel}")

    required_always = [ROOT / "README.md"]
    for req in required_always:
        if not req.is_file():
            errors.append(f"缺少必要文件：{req.relative_to(ROOT)}")

    gate_touched = any(
        rel.startswith(prefix) or rel == prefix.rstrip("/")
        for rel in paths
        for prefix in GATE_TOUCH_PREFIXES
    )
    if gate_touched and not (ROOT / "docs/merge-gate.md").is_file():
        errors.append("變更了閘門相關檔，但缺少 docs/merge-gate.md")

    if any(rel.startswith("scripts/") and rel.endswith(".py") for rel in paths):
        if not (ROOT / "docs/design").is_dir():
            errors.append("變更了 scripts/ 但缺少 docs/design/")

    design_paths = _design_files([ROOT / rel for rel in paths])
    if not paths:
        design_paths = _design_files(list((ROOT / "docs/design").rglob("*.md")))

    for doc in design_paths:
        rel = doc.relative_to(ROOT)
        doc_errors = check_design(doc.read_text(encoding="utf-8"), str(rel))
        errors.extend(doc_errors)

    return errors


def main() -> int:
    base = _usable_sha(os.environ.get("BASE_SHA") or "")
    try:
        files = changed_files(base or None)
    except RuntimeError as exc:
        print(f"FAIL 無法列出變更檔案：{exc}")
        return 2
    errors = check(files)
    if errors:
        print("機械檢查未通過：")
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print("PASS 機械檢查通過")
    return 0


if __name__ == "__main__":
    sys.exit(main())
