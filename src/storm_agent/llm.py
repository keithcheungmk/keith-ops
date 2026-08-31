from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Protocol

from storm_agent import prompts
from storm_agent.config import StormConfig


class LanguageModel(Protocol):
    def complete(self, prompt: str, *, fast: bool = False) -> str: ...

    def related_topics(self, topic: str) -> str: ...

    def personas(self, topic: str, examples: str) -> str: ...

    def ask_question(self, topic: str, persona: str, conv: str) -> str: ...

    def question_to_queries(self, topic: str, question: str) -> str: ...

    def answer_question(self, topic: str, question: str, info: str) -> str: ...

    def draft_outline(self, topic: str) -> str: ...

    def refine_outline(self, topic: str, old_outline: str, conv: str) -> str: ...

    def write_section(self, topic: str, section: str, subsections: str, info: str) -> str: ...

    def polish_article(self, article: str) -> str: ...

    def lead_section(self, article: str) -> str: ...

    def five_lens_scan(self, topic: str, evidence: str) -> str: ...

    def contradiction_map(self, topic: str, lens_scan: str, evidence: str) -> str: ...

    def synthesis_brief(self, topic: str, contradiction_map: str, lens_scan: str) -> str: ...

    def peer_review(self, topic: str, synthesis_brief: str, contradiction_map: str) -> str: ...

    def rewrite_brief(
        self, topic: str, synthesis_brief: str, peer_review: str, contradiction_map: str
    ) -> str: ...

    def briefing_slides(
        self,
        topic: str,
        synthesis_brief: str,
        contradiction_map: str,
        lens_scan: str,
    ) -> str: ...

    def stage_review(
        self,
        topic: str,
        headline: str,
        source_count: int,
        related_summary: str,
        perspectives_summary: str,
        conversation_summary: str,
        outline: str,
        lens_scan: str,
        contradiction_map: str,
        synthesis_brief: str,
        peer_review: str,
    ) -> str: ...


class BaseLM:
    def complete(self, prompt: str, *, fast: bool = False) -> str:
        raise NotImplementedError

    def related_topics(self, topic: str) -> str:
        return self.complete(prompts.RELATED_TOPICS.format(topic=topic), fast=True)

    def personas(self, topic: str, examples: str) -> str:
        return self.complete(prompts.GEN_PERSONA.format(topic=topic, examples=examples))

    def ask_question(self, topic: str, persona: str, conv: str) -> str:
        return self.complete(
            prompts.ASK_QUESTION_WITH_PERSONA.format(
                topic=topic, persona=persona, conv=conv
            ),
            fast=True,
        )

    def question_to_queries(self, topic: str, question: str) -> str:
        return self.complete(
            prompts.QUESTION_TO_QUERY.format(topic=topic, question=question),
            fast=True,
        )

    def answer_question(self, topic: str, question: str, info: str) -> str:
        return self.complete(
            prompts.ANSWER_QUESTION.format(topic=topic, question=question, info=info),
            fast=True,
        )

    def draft_outline(self, topic: str) -> str:
        return self.complete(prompts.DRAFT_OUTLINE.format(topic=topic))

    def refine_outline(self, topic: str, old_outline: str, conv: str) -> str:
        return self.complete(
            prompts.REFINE_OUTLINE.format(
                topic=topic, old_outline=old_outline, conv=conv
            )
        )

    def write_section(self, topic: str, section: str, subsections: str, info: str) -> str:
        return self.complete(
            prompts.WRITE_SECTION.format(
                topic=topic, section=section, subsections=subsections, info=info
            )
        )

    def polish_article(self, article: str) -> str:
        return self.complete(prompts.POLISH_ARTICLE.format(article=article))

    def lead_section(self, article: str) -> str:
        return self.complete(prompts.LEAD_SECTION.format(article=article))

    def five_lens_scan(self, topic: str, evidence: str) -> str:
        return self.complete(
            prompts.FIVE_LENS_SCAN.format(topic=topic, evidence=evidence)
        )

    def contradiction_map(self, topic: str, lens_scan: str, evidence: str) -> str:
        return self.complete(
            prompts.CONTRADICTION_MAP.format(
                topic=topic, lens_scan=lens_scan, evidence=evidence
            )
        )

    def synthesis_brief(self, topic: str, contradiction_map: str, lens_scan: str) -> str:
        return self.complete(
            prompts.SYNTHESIS_BRIEF.format(
                topic=topic,
                contradiction_map=contradiction_map,
                lens_scan=lens_scan,
            )
        )

    def peer_review(self, topic: str, synthesis_brief: str, contradiction_map: str) -> str:
        return self.complete(
            prompts.PEER_REVIEW.format(
                topic=topic,
                synthesis_brief=synthesis_brief,
                contradiction_map=contradiction_map,
            )
        )

    def rewrite_brief(
        self, topic: str, synthesis_brief: str, peer_review: str, contradiction_map: str
    ) -> str:
        return self.complete(
            prompts.REWRITE_BRIEF.format(
                topic=topic,
                synthesis_brief=synthesis_brief,
                peer_review=peer_review,
                contradiction_map=contradiction_map,
            )
        )

    def briefing_slides(
        self,
        topic: str,
        synthesis_brief: str,
        contradiction_map: str,
        lens_scan: str,
    ) -> str:
        return self.complete(
            prompts.BRIEFING_SLIDES.format(
                topic=topic,
                synthesis_brief=synthesis_brief,
                contradiction_map=contradiction_map,
                lens_scan=lens_scan,
            )
        )

    def stage_review(
        self,
        topic: str,
        headline: str,
        source_count: int,
        related_summary: str,
        perspectives_summary: str,
        conversation_summary: str,
        outline: str,
        lens_scan: str,
        contradiction_map: str,
        synthesis_brief: str,
        peer_review: str,
    ) -> str:
        return self.complete(
            prompts.STAGE_REVIEW.format(
                topic=topic,
                headline=headline,
                source_count=source_count,
                related_summary=related_summary,
                perspectives_summary=perspectives_summary,
                conversation_summary=conversation_summary,
                outline=outline,
                lens_scan=lens_scan,
                contradiction_map=contradiction_map,
                synthesis_brief=synthesis_brief,
                peer_review=peer_review,
            )
        )


class OpenAICompatibleLM(BaseLM):
    def __init__(self, config: StormConfig, api_key: str | None = None) -> None:
        self.config = config
        self.api_key = api_key or os.getenv("OPENAI_API_KEY", "").strip()
        if not self.api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Export a key or run with --dry-run."
            )
        self.base_url = (
            os.getenv("OPENAI_BASE_URL", config.openai_base_url).rstrip("/")
        )

    def complete(self, prompt: str, *, fast: bool = False) -> str:
        model = self.config.fast_model if fast else self.config.model
        payload = {
            "model": model,
            "temperature": 1.0,
            "top_p": 0.9,
            "messages": [{"role": "user", "content": prompt}],
        }
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"LLM HTTP {exc.code}: {detail}") from exc
        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError(f"LLM returned no choices: {data}")
        return (choices[0].get("message") or {}).get("content") or ""


class DryRunLM(BaseLM):
    """Deterministic stand-in so the pipeline can be tested without API keys."""

    def complete(self, prompt: str, *, fast: bool = False) -> str:
        del fast
        if prompt.startswith("I'm writing a Wikipedia page"):
            return (
                "https://en.wikipedia.org/wiki/Knowledge_management\n"
                "https://en.wikipedia.org/wiki/Information_literacy\n"
                "https://en.wikipedia.org/wiki/Expository_writing"
            )
        if prompt.startswith("You need to select a group of Wikipedia editors"):
            return (
                "1. Historian: focuses on origins, timeline, and key people\n"
                "2. Practitioner: focuses on methods, tools, and day-to-day use\n"
                "3. Critic: focuses on limitations, bias, failure modes, and open debates"
            )
        if prompt.startswith("You are an experienced Wikipedia writer"):
            you_turns = prompt.count("\nYou: ")
            if you_turns == 0:
                return "What are the core ideas and original problem this topic was designed to solve?"
            if you_turns == 1:
                return "How is the method evaluated, and what limitations did experts identify?"
            return "Thank you so much for your help!"
        if prompt.startswith("You want to answer the question using Google search"):
            return "- STORM Stanford NLP Wikipedia generation\n- multi-perspective question asking LLM\n- FreshWiki evaluation"
        if prompt.startswith("You are an expert who can use information effectively"):
            if "Gathered information:\n" in prompt and prompt.strip().endswith(
                "Gathered information:"
            ):
                return "I cannot answer this question based on the available information."
            return (
                "STORM researches a topic by discovering perspectives and simulating "
                "grounded conversations before writing an outline [1]. Evaluation on "
                "FreshWiki found better organization and coverage than outline-driven RAG [2]."
            )
        if prompt.startswith("Write an outline for a Wikipedia page"):
            return (
                "# Background\n"
                "## Problem setting\n"
                "# Method\n"
                "## Perspective-guided question asking\n"
                "## Simulated conversations\n"
                "# Evaluation\n"
                "# Limitations"
            )
        if prompt.startswith("Improve an outline for a Wikipedia page"):
            return (
                "# Background\n"
                "## From-scratch long-form writing\n"
                "# Method\n"
                "## Perspective discovery\n"
                "## Retrieval-grounded conversations\n"
                "## Outline synthesis\n"
                "# Evaluation\n"
                "## FreshWiki\n"
                "# Limitations\n"
                "## Source bias and over-association"
            )
        if prompt.startswith("Write a Wikipedia section"):
            return (
                "# Section\n\n"
                "The system gathers evidence through multi-perspective conversations "
                "and then writes from the outline with citations [1]."
            )
        if prompt.startswith("You are a Wikipedia editor polishing"):
            body = prompt.split("Draft article:\n", 1)[-1]
            return body.split("Return the polished article:", 1)[0].strip()
        if prompt.startswith("Write a Wikipedia-style lead section"):
            return (
                "STORM is a Stanford NLP method for researching a topic and writing a "
                "Wikipedia-like article from scratch by combining retrieval with "
                "multi-perspective question asking."
            )
        if prompt.startswith("You are doing a five-lens scan"):
            return (
                "Practitioner: operators skip unused retrieval stages when cost matters.\n"
                "Scholar: NAACL 2024 found better organization than outline-driven RAG [1].\n"
                "Skeptic: Wikipedia-style output is still not publication-ready.\n"
                "Economist: cheaper models for conversation, stronger models for writing.\n"
                "Historian: pre-writing research is an old composition-studies idea."
            )
        if prompt.startswith("Map contradictions from the five-lens scan"):
            return (
                "Conflict: Scholar cites organization gains vs Skeptic on publication quality "
                "(high impact). Overlap: retrieval must precede writing. Blind spot: cost.\n"
                "Resolving question: which claims are citation-grounded?"
            )
        if prompt.startswith("Write a CEO-level research brief"):
            return (
                "Summary: STORM improves outline research by multi-perspective retrieval; "
                "it does not guarantee a finished encyclopedia page.\n"
                "Recommendation: keep citations and a contradiction map."
            )
        if prompt.startswith("Peer-review the synthesis"):
            return (
                "Weakest link: 'PhD-level in minutes' is marketing, not the paper.\n"
                "Missing sixth angle: the human editor who still has to check sources.\n"
                "Grade: B. Rewrite instruction: state that the four-prompt overlay is not the NAACL engine."
            )
        if prompt.startswith("Rewrite the synthesis brief"):
            return (
                "## What changed\n"
                "- Dropped the PhD-in-minutes claim (review: marketing).\n"
                "- Named the missing human editor (review: sixth angle).\n\n"
                "## Revised brief\n"
                "Summary: STORM improves outline research by multi-perspective retrieval; "
                "the four-prompt overlay is a thinking aid, not the NAACL engine.\n"
                "Recommendation: keep citations, a contradiction map, and a rewritten brief."
            )
        if prompt.startswith("Turn the rewritten synthesis brief into presentation slides"):
            return json.dumps(
                {
                    "headline": (
                        "STORM improves outline research by multi-perspective retrieval; "
                        "the four-prompt overlay is a thinking aid, not the NAACL engine."
                    ),
                    "slides": [
                        {
                            "layout": "title",
                            "kicker": "STORM briefing",
                            "title": "Stanford STORM",
                            "subtitle": "Retrieval first. The four-prompt overlay thinks about evidence.",
                        },
                        {
                            "layout": "split",
                            "kicker": "Fork",
                            "title": "Two different STORMs",
                            "left_title": "Paper",
                            "left": ["Perspectives, retrieval, cited article"],
                            "right_title": "Four prompts",
                            "right": ["Lenses on evidence already gathered"],
                        },
                        {
                            "layout": "bullets",
                            "kicker": "Peer review",
                            "title": "What changed",
                            "bullets": [
                                "Dropped the PhD-in-minutes claim",
                                "Named the missing human editor",
                            ],
                        },
                        {
                            "layout": "table",
                            "title": "Findings",
                            "headers": ["#", "Finding", "Confidence"],
                            "rows": [
                                ["1", "Retrieval must precede writing", "9"],
                                ["2", "Wikipedia-style output is not publication-ready", "8"],
                            ],
                        },
                    ],
                }
            )
        if prompt.startswith("Write the body of a REVIEW.md quick-scan"):
            return (
                "## Stage 1 — 相關頁面\n"
                "- Listed related Wikipedia pages for STORM and long-form writing\n"
                "- 全文 → [`01-related-articles.md`](01-related-articles.md)\n\n"
                "## Stage 3 — 檢索對話\n"
                "- Multi-perspective retrieval-grounded Q&A before outlining [1][2]\n"
                "- 全文 → [`03-conversations.md`](03-conversations.md)\n\n"
                "## Stage 10 — 決策簡報\n"
                "- Four-prompt overlay is a thinking aid, not the NAACL engine\n"
                "- 全文 → [`13-synthesis-brief.md`](13-synthesis-brief.md)\n"
            )
        return "OK"


def build_lm(config: StormConfig, *, dry_run: bool) -> LanguageModel:
    if dry_run:
        return DryRunLM()
    return OpenAICompatibleLM(config)
