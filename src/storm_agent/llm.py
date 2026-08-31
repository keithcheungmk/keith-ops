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
        return "OK"


def build_lm(config: StormConfig, *, dry_run: bool) -> LanguageModel:
    if dry_run:
        return DryRunLM()
    return OpenAICompatibleLM(config)
