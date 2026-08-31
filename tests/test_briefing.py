from storm_agent.briefing import (
    cooking_fume_slides,
    fallback_slides,
    parse_briefing_payload,
    readme_markdown,
    render_html,
)


def test_parse_json_and_render_contains_slide_sections() -> None:
    raw = """
    ```json
    {"headline": "Measure is not decide",
     "slides": [
       {"layout": "title", "title": "Oil fume", "subtitle": "Sensors measure; law decides"},
       {"layout": "bullets", "title": "What changed", "bullets": ["Lowered confidence"]}
     ]}
    ```
    """
    headline, slides = parse_briefing_payload(raw)
    assert headline == "Measure is not decide"
    html = render_html("topic", slides, headline=headline)
    assert html.count('<section class="slide') == 2
    assert "What changed" in html
    assert "ArrowRight" in html
    assert "slide title-slide active" in html
    assert 'classList.add("js")' in html


def test_fallback_slides_when_json_missing() -> None:
    slides = fallback_slides("T", "## What changed\n- Dropped a claim\nFinding one")
    html = render_html("T", slides)
    assert '<section class="slide' in html
    assert "What changed" in html


def test_readme_points_at_review_and_pages() -> None:
    text = readme_markdown(
        "T",
        headline="One line",
        slide_titles=["Cover", "Ask"],
        briefing_url="https://keithcheungmk.github.io/keith-ops/outputs/t/14-briefing.html",
    )
    assert "REVIEW.md" in text
    assert "keithcheungmk.github.io" in text
    assert "Cover" in text


def test_cooking_fume_deck_has_eleven_slides() -> None:
    headline, slides = cooking_fume_slides()
    assert len(slides) == 11
    html = render_html("cooking fume", slides, headline=headline)
    assert "量度同判定係兩件事" in html
    assert "評審逼改咗咩" in html
    assert html.count('<section class="slide') == 11
