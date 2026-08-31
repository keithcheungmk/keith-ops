from storm_agent.pages import briefing_pages_url
from storm_agent.review import cooking_fume_review_body, wrap_review


def test_briefing_pages_url() -> None:
    url = briefing_pages_url("my-topic", "https://keithcheungmk.github.io/keith-ops")
    assert url.endswith("/outputs/my-topic/14-briefing.html")


def test_wrap_review_includes_header() -> None:
    text = wrap_review(
        cooking_fume_review_body(),
        "Cooking fume",
        headline="Measure is not decide",
        briefing_url="https://example.com/deck.html",
        source_count=22,
    )
    assert text.startswith("# 快閱")
    assert "example.com/deck.html" in text
    assert "Stage 3" in text
    assert "仍缺證據" in text
