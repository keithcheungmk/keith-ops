from __future__ import annotations

import json
from pathlib import Path

from storm_agent.briefing import readme_markdown
from storm_agent.models import StormResult
from storm_agent.pages import briefing_pages_url


def topic_slug(topic: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in topic).strip("-")
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned[:80] or "topic"


def write_artifacts(
    result: StormResult,
    output_dir: Path,
    *,
    pages_base_url: str = "https://keithcheungmk.github.io/keith-ops",
) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)

    (output_dir / "00-topic.md").write_text(
        f"# Topic\n\n{result.topic}\n", encoding="utf-8"
    )

    related_lines = ["# Related Wikipedia articles\n"]
    for article in result.related_articles:
        related_lines.append(f"## {article.title}\n")
        related_lines.append(f"{article.url}\n")
        related_lines.append("```")
        related_lines.append(article.toc or "N/A")
        related_lines.append("```\n")
    (output_dir / "01-related-articles.md").write_text(
        "\n".join(related_lines), encoding="utf-8"
    )

    perspective_lines = ["# Perspectives\n"]
    for index, perspective in enumerate(result.perspectives, start=1):
        perspective_lines.append(f"{index}. **{perspective.name}**: {perspective.description}")
    (output_dir / "02-perspectives.md").write_text(
        "\n".join(perspective_lines) + "\n", encoding="utf-8"
    )

    conv_lines = ["# Simulated conversations\n"]
    for conversation in result.conversations:
        conv_lines.append(f"## {conversation.perspective.name}\n")
        conv_lines.append(conversation.perspective.description)
        conv_lines.append("")
        for turn_index, turn in enumerate(conversation.turns, start=1):
            conv_lines.append(f"### Turn {turn_index}")
            conv_lines.append(f"**Writer:** {turn.question}")
            conv_lines.append("")
            conv_lines.append(f"**Queries:** {', '.join(turn.search_queries) or 'n/a'}")
            conv_lines.append("")
            conv_lines.append(f"**Expert:** {turn.answer}")
            conv_lines.append("")
    (output_dir / "03-conversations.md").write_text(
        "\n".join(conv_lines), encoding="utf-8"
    )

    payload = [
        {
            "index": source.index,
            "title": source.title,
            "url": source.url,
            "snippet": source.snippet,
        }
        for source in result.sources
    ]
    (output_dir / "04-sources.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    (output_dir / "05-outline.md").write_text(
        "# Draft outline\n\n"
        + (result.draft_outline.to_markdown() or "_empty_")
        + "\n\n# Refined outline\n\n"
        + (result.outline.to_markdown() or "_empty_")
        + "\n",
        encoding="utf-8",
    )

    (output_dir / "06-article.md").write_text(
        result.article.strip() + "\n" if result.article else "", encoding="utf-8"
    )
    (output_dir / "07-report.md").write_text(
        f"# {result.topic}\n\n{result.polished_article.strip()}\n"
        if result.polished_article
        else f"# {result.topic}\n",
        encoding="utf-8",
    )

    references = ["# References\n"]
    for source in result.sources:
        references.append(f"{source.index}. [{source.title}]({source.url})")
    (output_dir / "08-references.md").write_text(
        "\n".join(references) + "\n", encoding="utf-8"
    )
    (output_dir / "09-five-lenses.md").write_text(
        (result.lens_scan or "_empty_") + "\n", encoding="utf-8"
    )
    (output_dir / "10-contradiction-map.md").write_text(
        (result.contradiction_map or "_empty_") + "\n", encoding="utf-8"
    )
    (output_dir / "11-synthesis-brief-draft.md").write_text(
        (result.synthesis_brief_draft or "_empty_") + "\n", encoding="utf-8"
    )
    (output_dir / "12-peer-review.md").write_text(
        (result.peer_review or "_empty_") + "\n", encoding="utf-8"
    )
    (output_dir / "13-synthesis-brief.md").write_text(
        (result.synthesis_brief or "_empty_") + "\n", encoding="utf-8"
    )
    (output_dir / "14-briefing.html").write_text(
        result.briefing_html or "_empty_\n", encoding="utf-8"
    )
    slug = output_dir.name
    briefing_url = briefing_pages_url(slug, pages_base_url)
    (output_dir / "REVIEW.md").write_text(
        result.review_md or "_empty_\n", encoding="utf-8"
    )
    (output_dir / "README.md").write_text(
        readme_markdown(
            result.topic,
            headline=result.briefing_headline,
            slide_titles=result.briefing_slide_titles,
            briefing_url=briefing_url,
        ),
        encoding="utf-8",
    )
    return output_dir
