from storm_agent.models import DialogueTurn
from storm_agent.parsing import (
    conversation_ended,
    extract_urls,
    format_conversation,
    parse_outline,
    parse_personas,
    parse_queries,
    parse_related_titles,
    strip_citations,
)


def test_extract_urls_and_titles() -> None:
    text = """
    Related pages:
    https://en.wikipedia.org/wiki/Information_literacy
    https://en.wikipedia.org/wiki/Knowledge_management.
    - Expository writing
    2. Academic writing
    """
    urls = extract_urls(text)
    assert urls[0].endswith("Information_literacy")
    assert urls[1].endswith("Knowledge_management")
    titles = parse_related_titles(text)
    assert "Expository writing" in titles
    assert "Academic writing" in titles


def test_parse_personas() -> None:
    personas = parse_personas(
        "1. Historian: origins and timeline\n"
        "2. Practitioner: methods and tools\n"
        "ignore this line\n"
        "3. Critic: limitations"
    )
    assert [p.name for p in personas] == ["Historian", "Practitioner", "Critic"]
    assert personas[0].description == "origins and timeline"


def test_parse_queries_respects_limit() -> None:
    raw = "- alpha\n- beta\n- gamma\n- delta"
    assert parse_queries(raw, 3) == ["alpha", "beta", "gamma"]


def test_conversation_end_phrase() -> None:
    assert conversation_ended("Thank you so much for your help!")
    assert conversation_ended("")
    assert not conversation_ended("What is the evaluation protocol?")


def test_parse_outline_tree() -> None:
    outline = parse_outline(
        "# Background\n## Problem\n# Method\n## Conversations\n### Follow-ups\n# Evaluation"
    )
    assert [node.title for node in outline.nodes] == ["Background", "Method", "Evaluation"]
    method = outline.nodes[1]
    assert method.children[0].title == "Conversations"
    assert method.children[0].children[0].title == "Follow-ups"
    assert method.descendant_titles() == ["Conversations", "Follow-ups"]


def test_format_conversation_omits_old_answers() -> None:
    turns = [
        DialogueTurn(question=f"q{i}", answer=f"a{i} [1]")
        for i in range(6)
    ]
    formatted = format_conversation(turns, keep_last=4)
    assert "q0" in formatted
    assert "Omit the answer" in formatted
    assert "a5" in formatted
    assert "[1]" not in formatted


def test_strip_citations() -> None:
    assert strip_citations("Claim [1] and [23].") == "Claim  and ."
