#!/usr/bin/env python3
"""Independent review — separate from tests. Writes 通過 / 要改."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from check_design import REQUIRED_SECTIONS, check_design  # noqa: E402

ROOT = _SCRIPTS.parent
SKIP_DESIGN = {
    "docs/design/TEMPLATE.md",
    "docs/design/samples/missing-fields.md",
}
REQUIRED_JOB_NAMES = ("tests", "mechanical-check", "independent-review")
SECRET_RE = re.compile(
    r"(-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----|"
    r"\bghp_[A-Za-z0-9]{20,}|\bgithub_pat_[A-Za-z0-9_]{20,})",
    re.MULTILINE,
)


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return ""
    return result.stdout


def changed_files(base_sha: str | None) -> list[str]:
    if not base_sha:
        return [ln for ln in _git("ls-files").splitlines() if ln]
    out = _git("diff", "--name-only", f"{base_sha}...HEAD") or _git(
        "diff", "--name-only", base_sha, "HEAD"
    )
    return [ln for ln in out.splitlines() if ln]


def _workflow_job_name(text: str) -> list[str]:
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


def review(files: list[str]) -> tuple[bool, list[str], str]:
    """Return (passed, issues, report). Never consults CI conclusions."""
    issues: list[str] = []
    notes: list[str] = []

    if not files:
        issues.append("沒有可審查的變更檔案清單")

    codeish = any(
        rel.startswith(("scripts/", ".github/workflows/")) or rel.endswith(".py")
        for rel in files
    )
    design_docs = [
        rel
        for rel in files
        if rel.startswith("docs/design/")
        and rel.endswith(".md")
        and rel not in SKIP_DESIGN
    ]
    if codeish and not design_docs:
        issues.append("改了程式或 workflow，但本 PR 沒有一頁設計文件")

    for rel in design_docs:
        path = ROOT / rel
        if not path.is_file():
            issues.append(f"設計文件不存在：{rel}")
            continue
        issues.extend(check_design(path.read_text(encoding="utf-8"), rel))

    for job in REQUIRED_JOB_NAMES:
        wf = ROOT / ".github" / "workflows" / f"{job}.yml"
        if not wf.is_file():
            issues.append(f"缺少 workflow：{wf.relative_to(ROOT)}")
            continue
        job_names = _workflow_job_name(wf.read_text(encoding="utf-8"))
        if job not in job_names:
            issues.append(f"{wf.name} 沒有固定檢查名稱的 job `{job}`")

    base = os.environ.get("BASE_SHA")
    if base:
        diff = _git("diff", f"{base}...HEAD") or _git("diff", base, "HEAD")
    else:
        diff = _git("diff")
    # Only scan added lines in non-doc files.
    added = []
    current_file = ""
    for ln in diff.splitlines():
        if ln.startswith("+++ b/"):
            current_file = ln[6:]
            continue
        if ln.startswith("+") and not ln.startswith("+++"):
            added.append((current_file, ln[1:]))
    for rel, line in added:
        if rel.startswith("docs/") or rel.startswith("README"):
            continue
        if SECRET_RE.search(line):
            issues.append(f"新增內容疑似私鑰或 GitHub token：{rel}")
            break

    passed = not issues
    conclusion = "通過" if passed else "要改"
    lines = [
        f"## 獨立審查結論：{conclusion}",
        "",
        "本檢查與 `tests` 分開執行，不把 CI 全綠當成審查通過。",
        f"審查檔案數：{len(files)}",
        f"設計文件：{', '.join(design_docs) if design_docs else '（無）'}",
        f"必填設計欄位：{'、'.join(REQUIRED_SECTIONS)}",
        "",
    ]
    if notes:
        lines.append("備註：")
        lines.extend(f"- {n}" for n in notes)
        lines.append("")
    if issues:
        lines.append("要改：")
        lines.extend(f"- {item}" for item in issues)
    else:
        lines.append("沒有要改的項目。")
    return passed, issues, "\n".join(lines) + "\n"


def main() -> int:
    base = os.environ.get("BASE_SHA")
    files = changed_files(base)
    passed, _issues, report = review(files)
    print(report, end="")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        Path(summary).write_text(report, encoding="utf-8")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
