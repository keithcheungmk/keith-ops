"""GitHub Pages URL helpers for STORM deliverables."""

from __future__ import annotations

DEFAULT_PAGES_BASE = "https://keithcheungmk.github.io/keith-ops"


def briefing_pages_url(slug: str, base: str = DEFAULT_PAGES_BASE) -> str:
    return f"{base.rstrip('/')}/outputs/{slug}/14-briefing.html"
