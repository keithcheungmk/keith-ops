from __future__ import annotations

import argparse
from pathlib import Path

from storm_agent.artifacts import topic_slug, write_artifacts
from storm_agent.config import StormConfig
from storm_agent.llm import CURSOR_LLM_MESSAGE, build_lm
from storm_agent.models import Source
from storm_agent.pipeline import StormRunner
from storm_agent.retrieval import StaticRetriever


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="storm",
        description=(
            "Offline STORM pipeline skeleton for CI. Real research is done by the "
            "Cursor agent (built-in LLM) — no OpenAI/Ollama keys."
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser(
        "analyze",
        help="Dry-run the artifact layout (use Cursor for real research)",
    )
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
    analyze.add_argument(
        "--dry-run",
        action="store_true",
        help="Required for CLI: run with a fake LLM (no external APIs)",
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
    args = build_parser().parse_args(argv)
    if args.command != "analyze":
        return 1

    if not args.dry_run:
        print(CURSOR_LLM_MESSAGE)
        return 2

    slug = topic_slug(args.topic)
    output_dir = Path(args.output_dir) if args.output_dir else Path("outputs") / slug
    config = StormConfig(
        output_dir=output_dir,
        max_conv_turn=args.max_conv_turn,
        max_perspective=args.max_perspective,
        search_top_k=args.search_top_k,
        strict_wiki_sources=args.strict_wiki_sources,
        offline=True,
    )
    lm = build_lm(config, dry_run=True)
    retriever = StaticRetriever(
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
    runner = StormRunner(config, lm, retriever)
    result = runner.run(
        args.topic,
        do_research=True,
        do_generate_outline=True,
        do_generate_article=not args.skip_article,
        do_polish_article=not args.skip_article and not args.skip_polish,
    )
    write_artifacts(result, output_dir, pages_base_url=config.pages_base_url)
    print(f"Wrote dry-run STORM artifacts to {output_dir}")
    print(f"Quick review: {output_dir / 'REVIEW.md'}")
    print(
        "For real research, ask Cursor (built-in LLM): "
        f'用 STORM 詳細分析：{args.topic}'
    )
    return 0
