#!/usr/bin/env python3
"""Validate a one-page design document for the keith-ops merge gate.

Required sections (Traditional Chinese headings):
  目標, 非目標, 一頁介面流程, 資料與元件變更,
  工作單元及各自完成條件, 風險, 需 Keith 決定的項目

Each work unit must declare 預計行數 strictly less than 300.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = (
    "目標",
    "非目標",
    "一頁介面流程",
    "資料與元件變更",
    "工作單元及各自完成條件",
    "風險",
    "需 Keith 決定的項目",
)

MAX_UNIT_LINES = 300
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
PLACEHOLDERS = {
    "",
    "tbd",
    "todo",
    "n/a",
    "na",
    "...",
    "待補",
    "待定",
    "（待補）",
    "(待補)",
}


def parse_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    order: list[str] = []
    current: str | None = None
    for raw in text.splitlines():
        match = HEADING_RE.match(raw)
        if match:
            title = match.group(2).strip()
            current = title
            if title not in sections:
                sections[title] = []
                order.append(title)
            continue
        if current is not None:
            sections[current].append(raw)
    return {name: "\n".join(lines).strip() for name, lines in sections.items()}


def _is_placeholder(body: str) -> bool:
    compact = re.sub(r"[\s*`#>|\-]+", "", body).lower()
    return compact in PLACEHOLDERS or len(body.strip()) < 8


def parse_work_units(body: str) -> list[tuple[str, int]]:
    """Parse a markdown table that has a 預計行數 column."""
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    header_idx = None
    headers: list[str] = []
    for i, ln in enumerate(lines):
        if "預計行數" not in ln or not ln.startswith("|"):
            continue
        headers = [c.strip() for c in ln.strip("|").split("|")]
        header_idx = i
        break
    if header_idx is None:
        return []

    try:
        size_col = next(i for i, h in enumerate(headers) if "預計行數" in h)
    except StopIteration:
        return []
    name_col = 0
    for i, h in enumerate(headers):
        if "單元" in h or "工作" in h:
            name_col = i
            break

    units: list[tuple[str, int]] = []
    for ln in lines[header_idx + 1 :]:
        if not ln.startswith("|"):
            continue
        if re.match(r"^\|[\s:|-]+\|$", ln.replace(" ", "")) or set(ln) <= set("| -:"):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) <= max(size_col, name_col):
            continue
        size_raw = cells[size_col]
        match = re.search(r"(\d+)", size_raw)
        if not match:
            continue
        units.append((cells[name_col] or f"unit-{len(units)+1}", int(match.group(1))))
    return units


def check_design(text: str, source: str) -> list[str]:
    errors: list[str] = []
    sections = parse_sections(text)
    present = set(sections)

    for name in REQUIRED_SECTIONS:
        if name not in present:
            errors.append(f"缺少欄位：{name}")
            continue
        if _is_placeholder(sections[name]):
            errors.append(f"欄位空白或仍是占位：{name}")

    extra = present - set(REQUIRED_SECTIONS) - set()
    _ = extra  # extra headings are allowed

    work_body = sections.get("工作單元及各自完成條件", "")
    units = parse_work_units(work_body)
    if "工作單元及各自完成條件" in present and not units:
        errors.append("工作單元表缺少可解析的「預計行數」列，或沒有任何工作單元")
    for name, size in units:
        if size >= MAX_UNIT_LINES:
            errors.append(
                f"工作單元「{name}」預計 {size} 行，必須少於 {MAX_UNIT_LINES} 行"
            )
        if size <= 0:
            errors.append(f"工作單元「{name}」預計行數必須為正整數")

    if errors:
        errors.insert(0, f"{source}: 設計檢查未通過（{len(errors)} 項）")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a keith-ops design document")
    parser.add_argument("path", type=Path, help="Path to a design markdown file")
    args = parser.parse_args(argv)
    path: Path = args.path
    if not path.is_file():
        print(f"FAIL {path}: 檔案不存在", file=sys.stderr)
        return 2
    errors = check_design(path.read_text(encoding="utf-8"), str(path))
    if errors:
        for line in errors:
            print(f"FAIL {line}")
        return 1
    print(f"PASS {path}: 欄位齊備，工作單元預計行數均 < {MAX_UNIT_LINES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
