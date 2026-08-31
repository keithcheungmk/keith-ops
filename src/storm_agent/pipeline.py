from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from storm_agent.artifacts import topic_slug
from storm_agent.briefing import (
    fallback_slides,
    parse_briefing_payload,
    render_html,
)
from storm_agent.config import StormConfig
from storm_agent.llm import LanguageModel
from storm_agent.models import (
    Conversation,
    DialogueTurn,
    Outline,
    Perspective,
    RelatedArticle,
    Source,
    StormResult,
)
from storm_agent.pages import briefing_pages_url
from storm_agent.review import fallback_review_body, wrap_review
from storm_agent.parsing import (
    conversation_ended,
    extract_urls,
    format_conversation,
    format_full_conversations,
    parse_outline,
    parse_personas,
    parse_queries,
    parse_related_titles,
)
from storm_agent.retrieval import (
    Retriever,
    format_info,
    number_sources,
    rank_sources,
    retrieve_many,
    wikipedia_search,
    wikipedia_toc,
)

BASIC_FACT_WRITER = Perspective(
    name="Basic fact writer",
    description="Basic fact writer focusing on broadly covering the basic facts about the topic.",
)

EXCLUDED_LEAD_HEADINGS = {"see also", "notes", "references", "external links", "contents"}


def _offline_related(raw: str) -> list[RelatedArticle]:
    articles: list[RelatedArticle] = []
    seen: set[str] = set()
    for url in extract_urls(raw):
        title = url.rstrip("/").rsplit("/", 1)[-1].replace("_", " ")
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        articles.append(RelatedArticle(title=title, url=url, toc="N/A"))
    for title in parse_related_titles(raw):
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        slug = title.replace(" ", "_")
        articles.append(
            RelatedArticle(
                title=title,
                url=f"https://en.wikipedia.org/wiki/{slug}",
                toc="N/A",
            )
        )
    return articles[:6]


def discover_related_articles(
    topic: str,
    lm: LanguageModel,
    retriever: Retriever,
    *,
    offline: bool = False,
) -> list[RelatedArticle]:
    raw = lm.related_topics(topic)
    if offline:
        return _offline_related(raw)
    candidates = extract_urls(raw) + parse_related_titles(raw)
    articles: list[RelatedArticle] = []
    seen: set[str] = set()
    for candidate in candidates:
        try:
            title, url, toc = wikipedia_toc(candidate)
        except Exception:
            try:
                hits = wikipedia_search(candidate, k=1) or retriever.search(candidate, 1)
            except Exception:
                continue
            if not hits:
                continue
            try:
                title, url, toc = wikipedia_toc(hits[0].title or candidate)
            except Exception:
                continue
        key = title.lower()
        if key in seen:
            continue
        seen.add(key)
        articles.append(RelatedArticle(title=title, url=url, toc=toc or "N/A"))
        if len(articles) >= 6:
            break
    return articles or _offline_related(raw)


def identify_perspectives(
    topic: str,
    related: list[RelatedArticle],
    lm: LanguageModel,
    max_perspective: int,
) -> list[Perspective]:
    examples = "N/A"
    if related:
        examples = "\n----------\n".join(
            f"Title: {item.title}\nTable of Contents: {item.toc or 'N/A'}"
            for item in related
        )
    personas = parse_personas(lm.personas(topic, examples))
    unique: list[Perspective] = [BASIC_FACT_WRITER]
    seen = {BASIC_FACT_WRITER.name.lower()}
    for persona in personas:
        key = persona.name.lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(persona)
        if len(unique) >= max_perspective + 1:
            break
    return unique


def simulate_conversation(
    topic: str,
    perspective: Perspective,
    lm: LanguageModel,
    retriever: Retriever,
    config: StormConfig,
) -> Conversation:
    conversation = Conversation(perspective=perspective)
    for _ in range(config.max_conv_turn):
        question = lm.ask_question(
            topic,
            perspective.as_persona(),
            format_conversation(conversation.turns),
        ).strip()
        if conversation_ended(question):
            break
        queries = parse_queries(
            lm.question_to_queries(topic, question),
            config.max_search_queries_per_turn,
        ) or [question]
        hits = retrieve_many(
            retriever,
            queries,
            config.search_top_k,
            strict_wiki_sources=config.strict_wiki_sources,
        )
        numbered = number_sources(hits)
        info = format_info(numbered)
        if numbered:
            answer = lm.answer_question(topic, question, info).strip()
        else:
            answer = (
                "Sorry, I cannot find information for this question. "
                "Please ask another question."
            )
        conversation.turns.append(
            DialogueTurn(
                question=question,
                answer=answer,
                search_queries=queries,
                sources=numbered,
            )
        )
    return conversation


def research(
    topic: str,
    lm: LanguageModel,
    retriever: Retriever,
    config: StormConfig,
) -> tuple[list[RelatedArticle], list[Perspective], list[Conversation]]:
    related = discover_related_articles(
        topic, lm, retriever, offline=config.offline
    )
    perspectives = identify_perspectives(
        topic, related, lm, config.max_perspective
    )
    conversations: list[Conversation] = []
    workers = max(1, min(config.max_thread_num, len(perspectives)))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {
            executor.submit(
                simulate_conversation, topic, perspective, lm, retriever, config
            ): perspective
            for perspective in perspectives
        }
        for future in as_completed(futures):
            conversations.append(future.result())
    conversations.sort(key=lambda item: perspectives.index(item.perspective))
    return related, perspectives, conversations


def collect_sources(conversations: list[Conversation]) -> list[Source]:
    collected: list[Source] = []
    seen: set[str] = set()
    for conversation in conversations:
        for turn in conversation.turns:
            for source in turn.sources:
                if source.url in seen:
                    continue
                seen.add(source.url)
                collected.append(source)
    return number_sources(collected)


def generate_outline(
    topic: str, conversations: list[Conversation], lm: LanguageModel
) -> tuple[Outline, Outline]:
    draft = parse_outline(lm.draft_outline(topic))
    refined = parse_outline(
        lm.refine_outline(
            topic,
            draft.to_markdown() or "# Background\n# Method\n# Impact",
            format_full_conversations(conversations),
        )
    )
    if not refined.nodes:
        refined = draft
    return draft, refined


def generate_article(
    topic: str, outline: Outline, sources: list[Source], lm: LanguageModel
) -> str:
    sections: list[str] = []
    for node in outline.top_level():
        if node.title.strip().lower() in EXCLUDED_LEAD_HEADINGS:
            continue
        query = " ".join([topic, node.title, *node.descendant_titles()])
        relevant = rank_sources(query, sources, k=8) or sources[:8]
        numbered = number_sources(relevant)
        subsections = "\n".join(f"- {title}" for title in node.descendant_titles()) or "N/A"
        body = lm.write_section(
            topic,
            node.title,
            subsections,
            format_info(numbered),
        ).strip()
        if body:
            sections.append(body)
    return "\n\n".join(sections).strip()


def polish_article(article: str, lm: LanguageModel) -> str:
    if not article.strip():
        return article
    polished = lm.polish_article(article).strip() or article
    lead = lm.lead_section(polished).strip()
    if lead:
        return f"{lead}\n\n{polished}".strip()
    return polished


def _evidence_pack(
    conversations: list[Conversation], sources: list[Source], article: str
) -> str:
    conv = format_full_conversations(conversations)
    refs = "\n".join(
        f"[{source.index}] {source.title} ({source.url})" for source in sources[:40]
    )
    body = article[:6000]
    text = f"{conv}\n\nSources:\n{refs}\n\nDraft:\n{body}"
    return text[:18000]


def _summarize_related(related: list[RelatedArticle]) -> str:
    if not related:
        return "N/A"
    return "\n".join(f"- {item.title}" for item in related[:8])


def _summarize_perspectives(perspectives: list[Perspective]) -> str:
    if not perspectives:
        return "N/A"
    return "\n".join(f"- {p.as_persona()}" for p in perspectives)


def _summarize_conversations(conversations: list[Conversation]) -> str:
    lines: list[str] = []
    for conversation in conversations:
        if not conversation.turns:
            continue
        last = conversation.turns[-1].answer
        snippet = last[:400] + ("..." if len(last) > 400 else "")
        lines.append(f"**{conversation.perspective.name}:** {snippet}")
    return "\n\n".join(lines[:6]) or "N/A"


def build_review(
    topic: str,
    headline: str,
    related: list[RelatedArticle],
    perspectives: list[Perspective],
    conversations: list[Conversation],
    sources: list[Source],
    outline: Outline,
    lens_scan: str,
    contradiction_map: str,
    synthesis_brief: str,
    peer_review: str,
    lm: LanguageModel,
    *,
    slug: str,
    pages_base_url: str,
) -> str:
    briefing_url = briefing_pages_url(slug, pages_base_url)
    body = lm.stage_review(
        topic,
        headline,
        len(sources),
        _summarize_related(related),
        _summarize_perspectives(perspectives),
        _summarize_conversations(conversations),
        outline.to_markdown() or "N/A",
        lens_scan,
        contradiction_map,
        synthesis_brief,
        peer_review,
    ).strip()
    if not body:
        body = fallback_review_body(topic, len(sources), len(perspectives))
    return wrap_review(
        body,
        topic,
        headline=headline or topic,
        briefing_url=briefing_url,
        source_count=len(sources),
    )


def build_briefing(
    topic: str,
    synthesis_brief: str,
    contradiction_map: str,
    lens_scan: str,
    lm: LanguageModel,
) -> tuple[str, str, list[str]]:
    raw = lm.briefing_slides(
        topic, synthesis_brief, contradiction_map, lens_scan
    ).strip()
    headline, slides = parse_briefing_payload(raw)
    if not slides:
        slides = fallback_slides(topic, synthesis_brief)
    if not headline:
        headline = slides[0].subtitle or slides[0].title
    html = render_html(topic, slides, headline=headline)
    return headline, html, [slide.title for slide in slides]


def critique(
    topic: str,
    related: list[RelatedArticle],
    perspectives: list[Perspective],
    conversations: list[Conversation],
    sources: list[Source],
    outline: Outline,
    article: str,
    lm: LanguageModel,
    *,
    slug: str,
    pages_base_url: str,
) -> tuple[str, str, str, str, str, str, str, list[str], str]:
    evidence = _evidence_pack(conversations, sources, article)
    lens_scan = lm.five_lens_scan(topic, evidence).strip()
    contradiction_map = lm.contradiction_map(topic, lens_scan, evidence).strip()
    draft = lm.synthesis_brief(topic, contradiction_map, lens_scan).strip()
    peer_review = lm.peer_review(topic, draft, contradiction_map).strip()
    revised = lm.rewrite_brief(topic, draft, peer_review, contradiction_map).strip()
    headline, briefing_html, slide_titles = build_briefing(
        topic, revised, contradiction_map, lens_scan, lm
    )
    review_md = build_review(
        topic,
        headline,
        related,
        perspectives,
        conversations,
        sources,
        outline,
        lens_scan,
        contradiction_map,
        revised,
        peer_review,
        lm,
        slug=slug,
        pages_base_url=pages_base_url,
    )
    return (
        lens_scan,
        contradiction_map,
        draft,
        peer_review,
        revised,
        headline,
        briefing_html,
        slide_titles,
        review_md,
    )


class StormRunner:
    def __init__(
        self,
        config: StormConfig,
        lm: LanguageModel,
        retriever: Retriever,
    ) -> None:
        self.config = config
        self.lm = lm
        self.retriever = retriever

    def run(
        self,
        topic: str,
        *,
        do_research: bool = True,
        do_generate_outline: bool = True,
        do_generate_article: bool = True,
        do_polish_article: bool = True,
        prior: StormResult | None = None,
    ) -> StormResult:
        related: list[RelatedArticle] = prior.related_articles if prior else []
        perspectives: list[Perspective] = prior.perspectives if prior else []
        conversations: list[Conversation] = prior.conversations if prior else []
        sources: list[Source] = prior.sources if prior else []
        draft = prior.draft_outline if prior else Outline()
        outline = prior.outline if prior else Outline()
        article = prior.article if prior else ""
        polished = prior.polished_article if prior else ""
        lens_scan = prior.lens_scan if prior else ""
        contradiction_map = prior.contradiction_map if prior else ""
        synthesis_brief_draft = prior.synthesis_brief_draft if prior else ""
        peer_review = prior.peer_review if prior else ""
        synthesis_brief = prior.synthesis_brief if prior else ""
        briefing_headline = prior.briefing_headline if prior else ""
        briefing_html = prior.briefing_html if prior else ""
        briefing_slide_titles = prior.briefing_slide_titles if prior else []
        review_md = prior.review_md if prior else ""

        if do_research:
            related, perspectives, conversations = research(
                topic, self.lm, self.retriever, self.config
            )
            sources = collect_sources(conversations)

        if do_generate_outline:
            draft, outline = generate_outline(topic, conversations, self.lm)

        if do_generate_article:
            article = generate_article(topic, outline, sources, self.lm)

        if do_polish_article:
            polished = polish_article(article, self.lm)
        elif article:
            polished = article

        if do_research or do_generate_article:
            (
                lens_scan,
                contradiction_map,
                synthesis_brief_draft,
                peer_review,
                synthesis_brief,
                briefing_headline,
                briefing_html,
                briefing_slide_titles,
                review_md,
            ) = critique(
                topic,
                related,
                perspectives,
                conversations,
                sources,
                outline,
                polished or article,
                self.lm,
                slug=topic_slug(topic),
                pages_base_url=self.config.pages_base_url,
            )

        return StormResult(
            topic=topic,
            related_articles=related,
            perspectives=perspectives,
            conversations=conversations,
            sources=sources,
            draft_outline=draft,
            outline=outline,
            article=article,
            polished_article=polished,
            lens_scan=lens_scan,
            contradiction_map=contradiction_map,
            synthesis_brief_draft=synthesis_brief_draft,
            peer_review=peer_review,
            synthesis_brief=synthesis_brief,
            briefing_html=briefing_html,
            briefing_headline=briefing_headline,
            briefing_slide_titles=briefing_slide_titles,
            review_md=review_md,
        )
