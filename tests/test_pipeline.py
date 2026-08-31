from pathlib import Path

from storm_agent.artifacts import write_artifacts
from storm_agent.config import StormConfig
from storm_agent.llm import DryRunLM
from storm_agent.models import Source
from storm_agent.pipeline import BASIC_FACT_WRITER, StormRunner
from storm_agent.retrieval import StaticRetriever


def test_dry_run_pipeline_produces_outline_and_report(tmp_path: Path) -> None:
    sources = [
        Source(
            url="https://storm-project.stanford.edu/research/storm/",
            title="Stanford STORM",
            snippet="Perspective-guided conversations collect references before outlining.",
        ),
        Source(
            url="https://aclanthology.org/2024.naacl-long.347/",
            title="STORM paper",
            snippet="FreshWiki found better organization and broader coverage.",
        ),
    ]
    config = StormConfig(
        output_dir=tmp_path,
        max_conv_turn=3,
        max_perspective=3,
        search_top_k=3,
        max_thread_num=2,
        offline=True,
    )
    runner = StormRunner(config, DryRunLM(), StaticRetriever(sources))
    result = runner.run("Stanford STORM")

    assert result.related_articles
    assert result.perspectives[0] == BASIC_FACT_WRITER
    assert len(result.perspectives) == 4
    assert len(result.conversations) == 4
    for conversation in result.conversations:
        assert 1 <= len(conversation.turns) <= 2
        assert conversation.turns[0].search_queries
        assert conversation.turns[0].sources
    assert result.outline.nodes
    assert "Method" in result.outline.to_markdown()
    assert result.article
    assert "STORM" in result.polished_article
    assert result.lens_scan
    assert result.contradiction_map
    assert result.synthesis_brief
    assert result.synthesis_brief_draft
    assert result.peer_review
    assert result.synthesis_brief != result.synthesis_brief_draft
    assert "What changed" in result.synthesis_brief
    assert result.briefing_html
    assert '<section class="slide' in result.briefing_html
    assert "What changed" in result.briefing_html
    assert result.briefing_headline
    assert result.review_md
    assert "Stage 1" in result.review_md or "Stage 3" in result.review_md

    write_artifacts(result, tmp_path, pages_base_url="https://example.github.io/keith-ops")
    expected = [
        "REVIEW.md",
        "README.md",
        "00-topic.md",
        "01-related-articles.md",
        "02-perspectives.md",
        "03-conversations.md",
        "04-sources.json",
        "05-outline.md",
        "06-article.md",
        "07-report.md",
        "08-references.md",
        "09-five-lenses.md",
        "10-contradiction-map.md",
        "11-synthesis-brief-draft.md",
        "12-peer-review.md",
        "13-synthesis-brief.md",
        "14-briefing.html",
    ]
    for name in expected:
        path = tmp_path / name
        assert path.is_file(), name
        assert path.stat().st_size > 0, name


def test_cli_dry_run(tmp_path: Path, monkeypatch) -> None:
    from storm_agent.cli import main

    monkeypatch.chdir(tmp_path)
    code = main(["analyze", "Stanford STORM", "--dry-run", "-o", str(tmp_path / "out")])
    assert code == 0
    assert (tmp_path / "out" / "13-synthesis-brief.md").is_file()
    brief = (tmp_path / "out" / "13-synthesis-brief.md").read_text(encoding="utf-8")
    assert "What changed" in brief
    assert (tmp_path / "out" / "REVIEW.md").is_file()
    review = (tmp_path / "out" / "REVIEW.md").read_text(encoding="utf-8")
    assert "Stage" in review
    html = (tmp_path / "out" / "14-briefing.html").read_text(encoding="utf-8")
    assert '<section class="slide' in html
    readme = (tmp_path / "out" / "README.md").read_text(encoding="utf-8")
    assert "REVIEW.md" in readme
    assert "14-briefing.html" in readme


def test_cli_without_dry_run_redirects_to_cursor(tmp_path: Path, monkeypatch, capsys) -> None:
    from storm_agent.cli import main

    monkeypatch.chdir(tmp_path)
    code = main(["analyze", "Some topic", "-o", str(tmp_path / "out")])
    assert code == 2
    out = capsys.readouterr().out
    assert "Cursor" in out
    assert "OpenAI" in out or "Ollama" in out
    assert not (tmp_path / "out").exists()
