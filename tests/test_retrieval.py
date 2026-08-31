from storm_agent.models import Source
from storm_agent.retrieval import rank_sources, tokenize


def test_rank_sources_prefers_lexical_overlap() -> None:
    sources = [
        Source(url="https://a.example/edu", title="Unrelated", snippet="cooking recipes"),
        Source(
            url="https://b.example/edu",
            title="STORM",
            snippet="perspective guided question asking and outline synthesis",
        ),
        Source(url="https://c.example/edu", title="Other", snippet=""),
    ]
    ranked = rank_sources("perspective question asking", sources, k=2)
    assert ranked[0].title == "STORM"
    assert all(item.snippet for item in ranked)


def test_tokenize_lowercases() -> None:
    assert tokenize("STORM-Wiki Outline") == ["storm", "wiki", "outline"]
