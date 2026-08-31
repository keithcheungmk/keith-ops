from __future__ import annotations

import re
from urllib.parse import urlparse

from storm_agent.models import Outline, OutlineNode, Perspective

WIKI_URL_RE = re.compile(r"https?://[^\s\]\)>]+", re.IGNORECASE)
PERSONA_RE = re.compile(r"^\s*\d+\.\s*(.+)$")
QUERY_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s*(.+)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
END_CONVERSATION = "thank you so much for your help"


def extract_urls(text: str) -> list[str]:
    urls: list[str] = []
    for match in WIKI_URL_RE.findall(text or ""):
        cleaned = match.rstrip(".,;:)")
        if cleaned not in urls:
            urls.append(cleaned)
    return urls


def parse_related_titles(text: str) -> list[str]:
    titles: list[str] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip().lstrip("-*").strip()
        if not line or line.lower().startswith("topic"):
            continue
        if "http" in line.lower():
            continue
        line = re.sub(r"^\d+[.)]\s*", "", line).strip().strip('"')
        if line:
            titles.append(line)
    return titles


def parse_personas(text: str) -> list[Perspective]:
    personas: list[Perspective] = []
    for raw_line in (text or "").splitlines():
        match = PERSONA_RE.search(raw_line)
        if not match:
            continue
        body = match.group(1).strip()
        if ":" in body:
            name, description = body.split(":", 1)
        else:
            name, description = body, ""
        personas.append(
            Perspective(name=name.strip(), description=description.strip())
        )
    return personas


def parse_queries(text: str, limit: int) -> list[str]:
    queries: list[str] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        match = QUERY_RE.match(line)
        query = match.group(1) if match else line
        query = query.strip().strip('"').strip("'")
        query = query.lstrip("- ").strip()
        if query and query not in queries:
            queries.append(query)
        if len(queries) >= limit:
            break
    return queries


def conversation_ended(question: str) -> bool:
    normalized = (question or "").strip().lower()
    if not normalized:
        return True
    return normalized.startswith(END_CONVERSATION)


def parse_outline(text: str) -> Outline:
    nodes: list[OutlineNode] = []
    stack: list[OutlineNode] = []
    for raw_line in (text or "").splitlines():
        match = HEADING_RE.match(raw_line.strip())
        if not match:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        if not title:
            continue
        node = OutlineNode(title=title, level=level)
        while stack and stack[-1].level >= level:
            stack.pop()
        if stack:
            stack[-1].children.append(node)
        else:
            nodes.append(node)
        stack.append(node)
    return Outline(nodes=nodes)


def format_conversation(turns, keep_last: int = 4, max_chars: int = 12000) -> str:
    if not turns:
        return "N/A"
    lines: list[str] = []
    older = turns[:-keep_last]
    recent = turns[-keep_last:]
    for turn in older:
        lines.append(f"You: {turn.question}\nExpert: Omit the answer here due to space limit.")
    for turn in recent:
        lines.append(f"You: {turn.question}\nExpert: {strip_citations(turn.answer)}")
    text = "\n".join(lines).strip()
    return text[:max_chars] if len(text) > max_chars else text


def format_full_conversations(conversations) -> str:
    blocks: list[str] = []
    for conversation in conversations:
        blocks.append(f"Perspective: {conversation.perspective.as_persona()}")
        for turn in conversation.turns:
            blocks.append(
                f"Wikipedia Writer: {turn.question}\nExpert: {strip_citations(turn.answer)}"
            )
    text = "\n".join(blocks).strip()
    return text[:20000] if len(text) > 20000 else text


def strip_citations(text: str) -> str:
    return re.sub(r"\[\d+\]", "", text or "").strip()


def host_of(url: str) -> str:
    try:
        return urlparse(url).netloc.lower()
    except Exception:
        return ""
