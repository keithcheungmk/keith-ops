---
name: storm-analysis
description: Run Stanford STORM multi-perspective research before writing a long-form analysis of a new topic. Use when the user asks for detailed analysis, a Wikipedia-style report, deep research, or names STORM / Co-STORM.
---

# Stanford STORM topic analysis

STORM (Synthesis of Topic Outlines through Retrieval and Multi-perspective Question Asking) is a Stanford NLP method (Shao et al., NAACL 2024). Do **not** write a long article from a single prompt. Research first, then outline, then write with citations.

Official system: https://storm-project.stanford.edu/research/storm/
Paper: https://aclanthology.org/2024.naacl-long.347/
Code: https://github.com/stanford-oval/storm

This repository also has a local runner:

```bash
python -m storm_agent analyze "TOPIC" --dry-run
python -m storm_agent analyze "TOPIC" -o outputs/topic-slug
```

Prefer the local runner when `OPENAI_API_KEY` is available. Otherwise execute the stages below with web search / fetch tools.

## Non-negotiable rules

1. Never skip pre-writing. Never dump a report from parametric memory alone.
2. Ground every expert answer and article sentence on retrieved sources. If sources are missing, say so.
3. Filter out unreliable hosts (social media, tabloids, content farms). See `src/storm_agent/filter.py`.
4. Always include the default perspective: **Basic fact writer focusing on broadly covering the basic facts about the topic.**
5. Ask **one** question per conversation turn. Stop a perspective if the writer would say `Thank you so much for your help!`.
6. Write artifacts under `outputs/<topic-slug>/` using the filenames below. Do not leave the only copy in chat.

## Stage 1 — Survey related articles

Prompt an outline of closely related Wikipedia (or handbook) pages. Fetch their tables of contents. Drop boilerplate sections: See also, Notes, References, External links.

Save `01-related-articles.md`.

## Stage 2 — Identify perspectives

From those TOCs, pick up to `max_perspective` (default 3) editors with distinct roles. Prepend the basic-fact writer. Each persona is `Name: focus description`.

Save `02-perspectives.md`.

## Stage 3 — Simulated conversations (the actual research)

For each perspective, run up to `max_conv_turn` (default 3) turns:

1. **Writer** asks one perspective-guided question using the conversation history.
2. Split that question into 2–3 search queries.
3. Search, fetch, and **sift** sources.
4. **Expert** answers only from gathered snippets, with `[n]` citations.
5. Keep the history so later questions can be follow-ups, not paraphrases of turn 1.

Default total QA budget: `max_conv_turn * (max_perspective + 1)`.

Save `03-conversations.md` and `04-sources.json`.

## Stage 4 — Outline

1. Draft an outline from the topic alone (`#` / `##` / `###` headings only).
2. Refine it using **all** conversation transcripts so recovered details become sections.

Save `05-outline.md` with both draft and refined outlines.

## Stage 5 — Write, then polish

For each top-level section, retrieve the most relevant collected snippets (section title + subsection titles as the query) and write encyclopedic prose with inline citations. Then:

1. Remove duplicated sentences across sections.
2. Add a 2–4 paragraph lead summary.
3. Append a numbered references list.

Save `06-article.md`, `07-report.md`, `08-references.md`.

## Stage 6 — Five-lens scan (Nav overlay, evidence-only)

After retrieval exists, overlay five **structural** lenses on the gathered evidence. Do not replace domain personas. Do not invent sources.

1. Practitioner — day-to-day constraints academics skip
2. Scholar — what methods/papers actually say
3. Skeptic — strongest case against the mainstream recommendation
4. Economist — who benefits from the current narrative or market
5. Historian — earlier episodes of the same pattern

Save `09-five-lenses.md`.

## Stage 7 — Contradiction map

Let the lenses collide. Overlap = robust. Gaps nobody mentioned = blind spots. For each conflict: A vs B, why both partly right, decision impact high/medium/low. Name the one question that would resolve the biggest contradiction.

Save `10-contradiction-map.md`.

## Stage 8 — Synthesis brief (draft)

CEO-level brief: 3-sentence summary, what consensus gets right/misses, five findings with 1–10 confidence, one hidden connection, practical recommendation. Do not flatten contradictions.

Save `11-synthesis-brief-draft.md`. This is the pre-review draft, not the decision artifact.

## Stage 9 — Peer review

Harsh self-review: overconfident scores, weakest claim, over-represented lens, missing sixth angle, grade plus one rewrite instruction. Do **not** stop here.

Save `12-peer-review.md`.

## Stage 10 — Rewrite the brief

Apply every review finding. Do not invent sources: if evidence is missing, lower the score and name the gap. Output `## What changed` then the revised six-part brief.

Save `13-synthesis-brief.md`. This is the written decision brief, **not** the thing you hand the user first.

## Stage 11 — HTML briefing deck (the human deliverable)

Turn the rewritten brief into a short slide deck. One idea per slide. Do not dump Markdown. Do not invent sources.

Save `14-briefing.html` and `README.md`. GitHub and Cursor **do not** render `.html` as a webpage when you click the file (you see source). Put a working https preview link in the README (for example `https://raw.githack.com/<owner>/<repo>/<branch>/outputs/<slug>/14-briefing.html` or htmlpreview.github.io). Locally, open the file in Chrome/Safari via File → Open.

This is the **user-facing deliverable**. `00`–`13` are working papers.

## Output contract

```
outputs/<slug>/
  README.md                  ← tell the human to open the HTML first
  14-briefing.html           ← decision slides (open in a browser)
  00-topic.md
  01-related-articles.md
  02-perspectives.md
  03-conversations.md
  04-sources.json
  05-outline.md
  06-article.md
  07-report.md
  08-references.md
  09-five-lenses.md
  10-contradiction-map.md
  11-synthesis-brief-draft.md
  12-peer-review.md
  13-synthesis-brief.md
```

Final user-facing answer: **point to `14-briefing.html` first**, then the biggest contradiction, source count, what peer review forced to change, and pointers to `13-synthesis-brief.md` (written brief) and `07-report.md` (long cited article). Do not claim publication-ready Wikipedia quality or “PhD in minutes.” Academic STORM is a pre-writing aid; the four-prompt overlay is a thinking aid on top of retrieved evidence.

See `docs/four-prompt-vs-storm.md`.

## Co-STORM (optional, if the user wants to steer)

If the user wants to participate: keep a hierarchical mind map of concepts, let them inject an utterance, and have a moderator raise questions about retrieved-but-unused facts. Still finish with the same artifact set.
