#!/usr/bin/env python3
"""Minimal mechanical check: changed files, required docs, design fields."""

from __future__ import annotations

import os
import re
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
SKIP_DESIGN_REL = {
    "docs/design/TEMPLATE.md",
    "docs/design/samples/missing-fields.md",
}
GATE_TOUCH_PREFIXES = (
    ".github/workflows/",
    "scripts/",
    "docs/merge-gate.md",
)
REQUIRED_JOBS = (
    ("tests.yml", "tests"),
    ("mechanical-check.yml", "mechanical-check"),
)
SECRET_RE = re.compile(
    r"(-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
    r"\bghp_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,})",
    re.MULTILINE,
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


def resolve_base_sha(explicit: str | None, fallback: str | None = None) -> str | None:
    return _usable_sha(explicit) or _usable_sha(fallback)


def merge_base_with_main() -> str | None:
    """Dispatch has no pull_request.base.sha; compare against merge-base with main."""
    for cand in ("origin/main", "main"):
        try:
            out = _git("merge-base", "HEAD", cand).strip()
        except RuntimeError:
            continue
        if _usable_sha(out):
            print(f"無 pull_request.base.sha，改用 merge-base HEAD {cand} = {out[:12]}")
            return out
    return None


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


def _workflow_job_names(text: str) -> list[str]:
    names: list[str] = []
    in_jobs = False
    for raw in text.splitlines():
        if re.match(r"^jobs:\s*$", raw):
            in_jobs = True
            continue
        if in_jobs and re.match(r"^[A-Za-z0-9_-]+:\s*$", raw):
            in_jobs = False
        if not in_jobs:
            continue
        match = re.match(r"^  ([A-Za-z0-9_-]+):\s*$", raw)
        if match:
            names.append(match.group(1))
    return names


def _secret_hits(base_sha: str | None) -> list[str]:
    if base_sha:
        diff = subprocess.run(
            ["git", "diff", f"{base_sha}...HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        ).stdout
    else:
        diff = subprocess.run(
            ["git", "diff"], cwd=ROOT, capture_output=True, text=True, check=False
        ).stdout
    current = ""
    hits: list[str] = []
    for ln in diff.splitlines():
        if ln.startswith("+++ b/"):
            current = ln[6:]
            continue
        if ln.startswith("+") and not ln.startswith("+++"):
            if current.startswith("docs/") or current.startswith("README"):
                continue
            if SECRET_RE.search(ln[1:]):
                hits.append(current)
                break
    return hits


def check(paths: list[str], base_sha: str | None = None) -> list[str]:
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
    if gate_touched and not (ROOT / ".github/workflows/record-independent-review.yml").is_file():
        errors.append("缺少 .github/workflows/record-independent-review.yml")

    if any(rel.startswith("scripts/") and rel.endswith(".py") for rel in paths):
        if not (ROOT / "docs/design").is_dir():
            errors.append("變更了 scripts/ 但缺少 docs/design/")

    codeish = any(
        rel.startswith(("scripts/", ".github/workflows/")) or rel.endswith(".py")
        for rel in paths
    )
    design_rels = [
        rel
        for rel in paths
        if rel.startswith("docs/design/")
        and rel.endswith(".md")
        and rel not in SKIP_DESIGN_REL
    ]
    if codeish and not design_rels:
        errors.append("改了程式或 workflow，但本 PR 沒有一頁設計文件")

    for wf_name, job in REQUIRED_JOBS:
        wf = ROOT / ".github" / "workflows" / wf_name
        if not wf.is_file():
            errors.append(f"缺少 workflow：.github/workflows/{wf_name}")
            continue
        if job not in _workflow_job_names(wf.read_text(encoding="utf-8")):
            errors.append(f"{wf_name} 沒有固定檢查名稱的 job `{job}`")

    design_paths = _design_files([ROOT / rel for rel in paths])
    if not paths:
        design_paths = _design_files(list((ROOT / "docs/design").rglob("*.md")))

    for doc in design_paths:
        rel = doc.relative_to(ROOT)
        errors.extend(check_design(doc.read_text(encoding="utf-8"), str(rel)))

    errors.extend(f"新增內容疑似私鑰或 GitHub token：{p}" for p in _secret_hits(base_sha))
    return errors


def main() -> int:
    base = resolve_base_sha(os.environ.get("BASE_SHA") or "") or merge_base_with_main()
    if not base:
        print("FAIL 沒有 BASE_SHA 且無法 merge-base 對 main，拒絕用整個工作區代替 PR diff")
        return 2
    try:
        files = changed_files(base)
    except RuntimeError as exc:
        print(f"FAIL 無法列出變更檔案：{exc}")
        return 2
    errors = check(files, base)
    if errors:
        print("機械檢查未通過：")
        for err in errors:
            print(f"FAIL {err}")
        return 1
    print("PASS 機械檢查通過")
    return 0


if __name__ == "__main__":
    sys.exit(main())
