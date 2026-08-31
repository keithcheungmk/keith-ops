"""Prompts adapted from Stanford STORM (NAACL 2024) DSPy signatures.

Source: https://github.com/stanford-oval/storm
Paper: Shao et al., Assisting in Writing Wikipedia-like Articles From Scratch
with Large Language Models, NAACL 2024.
"""

RELATED_TOPICS = """I'm writing a Wikipedia page for a topic mentioned below. Please identify and recommend some Wikipedia pages on closely related subjects. I'm looking for examples that provide insights into interesting aspects commonly associated with this topic, or examples that help me understand the typical content and structure included in Wikipedia pages for similar topics.
Please list the urls in separate lines.

Topic of interest: {topic}
"""

GEN_PERSONA = """You need to select a group of Wikipedia editors who will work together to create a comprehensive article on the topic. Each of them represents a different perspective, role, or affiliation related to this topic. You can use other Wikipedia pages of related topics for inspiration. For each editor, add a description of what they will focus on.
Give your answer in the following format: 1. short summary of editor 1: description
2. short summary of editor 2: description
...

Topic of interest: {topic}
Wiki page outlines of related topics for inspiration:
{examples}
"""

ASK_QUESTION_WITH_PERSONA = """You are an experienced Wikipedia writer and want to edit a specific page. Besides your identity as a Wikipedia writer, you have specific focus when researching the topic.
Now, you are chatting with an expert to get information. Ask good questions to get more useful information.
When you have no more question to ask, say "Thank you so much for your help!" to end the conversation.
Please only ask a question at a time and don't ask what you have asked before. Your questions should be related to the topic you want to write.

Topic you want to write: {topic}
Your persona besides being a Wikipedia writer: {persona}
Conversation history:
{conv}

Ask one next question (or end the conversation):
"""

QUESTION_TO_QUERY = """You want to answer the question using Google search. What do you type in the search box?
Write the queries you will use in the following format:
- query 1
- query 2
...
- query n

Topic you are discussing about: {topic}
Question you want to answer: {question}
"""

ANSWER_QUESTION = """You are an expert who can use information effectively. You are chatting with a Wikipedia writer who wants to write a Wikipedia page on topic you know. You have gathered the related information and will now use the information to form a response.
Make your response as informative as possible, ensuring that every sentence is supported by the gathered information. If the gathered information is not directly related to the topic or question, provide the most relevant answer based on the available information. If no appropriate answer can be formulated, respond with, "I cannot answer this question based on the available information," and explain any limitations or gaps.
Try to use as many different sources as possible and do not hallucinate. Cite sources with [1], [2], ... matching the gathered information indices.

Topic you are discussing about: {topic}
Question:
{question}
Gathered information:
{info}

Now give your response:
"""

DRAFT_OUTLINE = """Write an outline for a Wikipedia page.
Here is the format of your writing:
1. Use "# Title" to indicate section title, "## Title" to indicate subsection title, "### Title" to indicate subsubsection title, and so on.
2. Do not include other information.
3. Do not include topic name itself in the outline.

The topic you want to write: {topic}

Write the Wikipedia page outline:
"""

REFINE_OUTLINE = """Improve an outline for a Wikipedia page. You already have a draft outline that covers the general information. Now you want to improve it based on the information learned from an information-seeking conversation to make it more informative.
Here is the format of your writing:
1. Use "# Title" to indicate section title, "## Title" to indicate subsection title, "### Title" to indicate subsubsection title, and so on.
2. Do not include other information.
3. Do not include topic name itself in the outline.

The topic you want to write: {topic}
Conversation history:
{conv}
Current outline:
{old_outline}

Write the Wikipedia page outline:
"""

WRITE_SECTION = """Write a Wikipedia section for the given topic. Use an encyclopedic, neutral tone.
Rules:
- Use only the gathered information. Do not invent facts.
- Cite sources inline with [1], [2], matching the gathered information indices.
- Cover the listed subsections if they are supported by the information.
- Do not repeat the main topic name as a heading.
- Write fluent paragraphs, not bullet lists, unless a list is clearly warranted.

Topic: {topic}
Section: {section}
Subsection headings to cover:
{subsections}
Gathered information:
{info}

Write the section (start with the section heading using markdown):
"""

POLISH_ARTICLE = """You are a Wikipedia editor polishing a draft article.
1. Remove duplicated sentences and redundant passages.
2. Keep every factual claim that has a citation.
3. Do not add new facts that are not in the draft.
4. Preserve markdown headings and inline citations like [1].

Draft article:
{article}

Return the polished article:
"""

LEAD_SECTION = """Write a Wikipedia-style lead section (the summary before the first heading) for the article below.
The lead should be 2-4 paragraphs, mention the topic in the first sentence, and not invent facts.
Do not include a heading. Do not add citations unless they already appear in the draft.

Article:
{article}

Lead section:
"""

FIVE_LENS_SCAN = """You are doing a five-lens scan of an already-researched topic. Use ONLY the gathered evidence. Do not invent sources. If a lens lacks evidence, say so.

Topic: {topic}

Gathered evidence (conversations, sources, draft article):
{evidence}

Answer as five experts. Each must disagree where the evidence supports it. Do not smooth contradictions.
For each lens give: core position, strongest cited evidence, one thing only this lens would notice.

1. Practitioner — day-to-day constraints academics skip
2. Scholar — what peer-reviewed or official methods actually say
3. Skeptic — strongest case against the mainstream recommendation
4. Economist — who benefits from the current narrative or equipment market
5. Historian — earlier episodes of the same pattern

Five-lens scan:
"""

CONTRADICTION_MAP = """Map contradictions from the five-lens scan and the gathered evidence. Do not invent new facts.

Topic: {topic}

Five-lens scan:
{lens_scan}

Evidence:
{evidence}

For each contradiction:
- Claim A vs Claim B (name the lenses)
- Why both could be partly right
- Decision impact: high / medium / low
Then list: overlap (all or most lenses agree) = robust; gaps (nobody covered this) = blind spots.
Name the one question that would resolve the biggest contradiction.

Contradiction map:
"""

SYNTHESIS_BRIEF = """Write a CEO-level research brief. Do not flatten contradictions. Use only the evidence.

Topic: {topic}

Contradiction map:
{contradiction_map}

Five-lens scan:
{lens_scan}

Structure:
1. Executive summary (3 sentences max)
2. What the consensus gets right
3. What the consensus misses
4. Five findings ranked by reliability, with a 1-10 confidence score each
5. One hidden connection across lenses
6. Practical recommendation

Synthesis brief:
"""

PEER_REVIEW = """Peer-review the synthesis as a harsh reviewer who has read all lenses and sources.

Topic: {topic}

Synthesis brief:
{synthesis_brief}

Contradiction map:
{contradiction_map}

1. CONFIDENCE: which scores are too high?
2. WEAKEST LINK: the claim you are least confident in, and what evidence would fix it
3. BIAS CHECK: which lens was over-represented?
4. MISSING SIXTH ANGLE: a perspective that would change conclusions
5. OVERALL GRADE and one rewrite instruction (do not rewrite the whole brief here)

Peer review:
"""

REWRITE_BRIEF = """Rewrite the synthesis brief so it actually fixes the peer-review findings.
Do not invent sources. If the review asks for missing evidence, lower the confidence score and name the gap instead of fabricating data.
Keep contradictions explicit. Keep the same six-part structure.

Topic: {topic}

Original brief:
{synthesis_brief}

Peer review:
{peer_review}

Contradiction map:
{contradiction_map}

Output exactly:

## What changed
- bullets: what you changed and why (map each to a review finding)

## Revised brief
1. Executive summary (3 sentences max)
2. What the consensus gets right
3. What the consensus misses
4. Five findings ranked by reliability, with a 1-10 confidence score each
5. One hidden connection across lenses
6. Practical recommendation

Rewritten brief:
"""

BRIEFING_SLIDES = """Turn the rewritten synthesis brief into presentation slides. This is the human-facing deliverable. Do not invent sources. Do not dump the brief as walls of text. One idea per slide. Prefer Traditional Chinese if the brief is in Chinese; otherwise match the brief language.

Topic: {topic}

Rewritten brief:
{synthesis_brief}

Contradiction map:
{contradiction_map}

Five-lens scan:
{lens_scan}

Return ONLY a JSON object (no markdown fence) with this shape:
{{
  "headline": "one-sentence conclusion for the README",
  "slides": [
    {{
      "layout": "title | bullets | split | table | cards",
      "kicker": "short eyebrow",
      "title": "slide title",
      "subtitle": "title slides only: the one-line finding",
      "bullets": ["short lines"],
      "highlight": "optional pull-quote on a bullets slide",
      "left_title": "split only",
      "left": ["..."],
      "right_title": "split only",
      "right": ["..."],
      "headers": ["table only"],
      "rows": [["table", "cells"]],
      "cards": [{{"label": "lens", "text": "one sentence"}}],
      "footnote": "citations like [1][3] or a caveat"
    }}
  ]
}}

Required slides (8–12 total):
1. Title: topic + one-line finding
2. The problem split (measure vs decide, or the equivalent fork)
3. The strongest jurisdiction / legal finding
4. The main instrument limit (what sensors can and cannot do)
5. Five-lens recap as cards (one sentence each)
6. Biggest contradiction + the question that would resolve it
7. Five findings as a table with confidence scores
8. What peer review changed
9. Practical recommendations (short bullets)
10. Missing evidence + where to audit (13-synthesis-brief, 07-report)

Keep bullets under 20 words. Keep citations as [n]. JSON only.
"""

STAGE_REVIEW = """Write the body of a REVIEW.md quick-scan document for a completed STORM run.
The reader opens this in Cursor or GitHub — NOT a slide deck. Each stage gets 3–5 short bullets max.
Do not invent sources. Use only the evidence below. Prefer Traditional Chinese if the brief is in Chinese.

Topic: {topic}

Headline: {headline}

Sources collected: {source_count}

Related articles:
{related_summary}

Perspectives:
{perspectives_summary}

Conversation highlights:
{conversation_summary}

Outline (refined):
{outline}

Five-lens scan:
{lens_scan}

Contradiction map:
{contradiction_map}

Rewritten synthesis brief:
{synthesis_brief}

Peer review:
{peer_review}

Required sections (use exactly these headings):

## Stage 1 — 相關頁面
(bullets + 全文 → [`01-related-articles.md`](01-related-articles.md))

## Stage 2 — 視角
(bullets + 全文 → [`02-perspectives.md`](02-perspectives.md))

## Stage 3 — 檢索對話
(bullets with strongest cited findings + 全文 → [`03-conversations.md`](03-conversations.md) · [`04-sources.json`](04-sources.json))

## Stage 4 — 大綱
(bullets + 全文 → [`05-outline.md`](05-outline.md))

## Stage 5 — 有引用長文
(bullets + 全文 → [`07-report.md`](07-report.md))

## Stage 6 — 五鏡
(bullets + 全文 → [`09-five-lenses.md`](09-five-lenses.md))

## Stage 7 — 最大矛盾
(one-line resolving question + bullets + 全文 → [`10-contradiction-map.md`](10-contradiction-map.md))

## Stage 8–10 — 決策簡報
(draft → review → rewrite highlights + Top findings with confidence + Top 3 recommendations + links to 11/12/13)

## Stage 11 — HTML 簡報
(one line: open via GitHub Pages link in header, not by clicking .html in editor + link to 14-briefing.html)

## 仍缺證據
(bullets of gaps only — no fabrication)

Output markdown body only. No top-level # title (wrapper adds it). No briefing URL line (wrapper adds it).
"""
