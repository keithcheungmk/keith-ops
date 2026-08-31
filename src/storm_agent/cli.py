from __future__ import annotations

import argparse
import os
from pathlib import Path

from storm_agent.artifacts import topic_slug, write_artifacts
from storm_agent.config import StormConfig
from storm_agent.llm import build_lm
from storm_agent.models import Source
from storm_agent.pipeline import StormRunner
from storm_agent.retrieval import CompositeRetriever, StaticRetriever


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="storm",
        description=(
            "Run Stanford STORM-style multi-perspective research and write a "
            "grounded report for a topic."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser("analyze", help="Research a topic and write a report")
    analyze.add_argument("topic", help="Topic to research")
    analyze.add_argument(
        "-o",
        "--output-dir",
        default="",
        help="Directory for artifacts (default: outputs/<topic-slug>)",
    )
    analyze.add_argument("--max-perspective", type=int, default=3)
    analyze.add_argument("--max-conv-turn", type=int, default=3)
    analyze.add_argument("--search-top-k", type=int, default=5)
    analyze.add_argument("--model", default=os.getenv("STORM_MODEL", "gpt-4o"))
    analyze.add_argument(
        "--fast-model", default=os.getenv("STORM_FAST_MODEL", "gpt-4o-mini")
    )
    analyze.add_argument(
        "--dry-run",
        action="store_true",
        help="Run the pipeline with a deterministic fake LLM and no live search",
    )
    analyze.add_argument("--skip-article", action="store_true")
    analyze.add_argument("--skip-polish", action="store_true")
    analyze.add_argument(
        "--strict-wiki-sources",
        action="store_true",
        help="Also drop Wikipedia and preprint hosts, matching official STORM filtering",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    _load_dotenv(Path("secrets.toml"))
    _load_dotenv(Path(".env"))
    args = build_parser().parse_args(argv)
    if args.command != "analyze":
        return 1

    slug = topic_slug(args.topic)
    output_dir = Path(args.output_dir) if args.output_dir else Path("outputs") / slug
    config = StormConfig(
        output_dir=output_dir,
        max_conv_turn=args.max_conv_turn,
        max_perspective=args.max_perspective,
        search_top_k=args.search_top_k,
        model=args.model,
        fast_model=args.fast_model,
        strict_wiki_sources=args.strict_wiki_sources,
        offline=args.dry_run,
    )
    lm = build_lm(config, dry_run=args.dry_run)
    retriever = (
        StaticRetriever(
            [
                Source(
                    url="https://storm-project.stanford.edu/research/storm/",
                    title="Stanford STORM research project",
                    snippet=(
                        "STORM discovers diverse perspectives, simulates retrieval-"
                        "grounded conversations, and synthesizes a topic outline "
                        "before writing a Wikipedia-like article."
                    ),
                ),
                Source(
                    url="https://aclanthology.org/2024.naacl-long.347/",
                    title="Assisting in Writing Wikipedia-like Articles From Scratch",
                    snippet=(
                        "FreshWiki evaluation found STORM articles more organized "
                        "and broader in coverage than an outline-driven RAG baseline."
                    ),
                ),
            ]
        )
        if args.dry_run
        else CompositeRetriever(strict_wiki_sources=args.strict_wiki_sources)
    )
    runner = StormRunner(config, lm, retriever)
    result = runner.run(
        args.topic,
        do_research=True,
        do_generate_outline=True,
        do_generate_article=not args.skip_article,
        do_polish_article=not args.skip_article and not args.skip_polish,
    )
    write_artifacts(result, output_dir, pages_base_url=config.pages_base_url)
    print(f"Wrote STORM artifacts to {output_dir}")
    print(f"Quick review: {output_dir / 'REVIEW.md'}")
    print(f"Briefing (GitHub Pages): {config.pages_base_url.rstrip('/')}/outputs/{slug}/14-briefing.html")
    print(f"Perspectives: {len(result.perspectives)}")
    print(f"Conversations: {len(result.conversations)}")
    print(f"Sources: {len(result.sources)}")
    print(f"Brief:  {output_dir / '13-synthesis-brief.md'}")
    print(f"Report: {output_dir / '07-report.md'}")
    return 0
