from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StormConfig:
    """Engine knobs aligned with Stanford STORM Wiki runner arguments.

    Total QA pairs is roughly ``max_conv_turn * (max_perspective + 1)``
    because a basic-fact writer is always added.
    """

    output_dir: Path = Path("outputs")
    max_conv_turn: int = 3
    max_perspective: int = 3
    max_search_queries_per_turn: int = 3
    search_top_k: int = 5
    max_thread_num: int = 4
    model: str = "gpt-4o"
    fast_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"
    strict_wiki_sources: bool = False
    pages_base_url: str = "https://keithcheungmk.github.io/keith-ops"
    offline: bool = False
    language: str = "en"
