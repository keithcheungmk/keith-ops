from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class RelatedArticle:
    title: str
    url: str
    toc: str


@dataclass
class Perspective:
    name: str
    description: str

    def as_persona(self) -> str:
        if self.description:
            return f"{self.name}: {self.description}"
        return self.name


@dataclass
class Source:
    url: str
    title: str
    snippet: str
    index: int = 0

    def citation_block(self) -> str:
        return f"[{self.index}] {self.title} ({self.url}): {self.snippet}"


@dataclass
class DialogueTurn:
    question: str
    answer: str
    search_queries: list[str] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)


@dataclass
class Conversation:
    perspective: Perspective
    turns: list[DialogueTurn] = field(default_factory=list)


@dataclass
class OutlineNode:
    title: str
    level: int
    children: list["OutlineNode"] = field(default_factory=list)

    def walk(self) -> list["OutlineNode"]:
        nodes = [self]
        for child in self.children:
            nodes.extend(child.walk())
        return nodes

    def descendant_titles(self) -> list[str]:
        return [node.title for node in self.walk()[1:]]

    def to_markdown(self) -> str:
        lines = [f"{'#' * self.level} {self.title}"]
        for child in self.children:
            lines.append(child.to_markdown())
        return "\n".join(lines)


@dataclass
class Outline:
    nodes: list[OutlineNode] = field(default_factory=list)

    def to_markdown(self) -> str:
        return "\n".join(node.to_markdown() for node in self.nodes).strip()

    def top_level(self) -> list[OutlineNode]:
        return [node for node in self.nodes if node.level == 1] or self.nodes


@dataclass
class ArticleSection:
    heading: str
    body: str


@dataclass
class StormResult:
    topic: str
    related_articles: list[RelatedArticle]
    perspectives: list[Perspective]
    conversations: list[Conversation]
    sources: list[Source]
    draft_outline: Outline
    outline: Outline
    article: str
    polished_article: str
    lens_scan: str = ""
    contradiction_map: str = ""
    synthesis_brief_draft: str = ""
    peer_review: str = ""
    synthesis_brief: str = ""
    briefing_html: str = ""
    briefing_headline: str = ""
    briefing_slide_titles: list[str] = field(default_factory=list)
    review_md: str = ""
    extras: dict[str, Any] = field(default_factory=dict)
