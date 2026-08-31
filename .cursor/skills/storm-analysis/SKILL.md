---
name: storm-analysis
description: Run Stanford STORM multi-perspective research before writing a long-form analysis of a new topic. Use when the user asks for detailed analysis, a Wikipedia-style report, deep research, or names STORM / Co-STORM.
---

# Stanford STORM topic analysis

STORM (Synthesis of Topic Outlines through Retrieval and Multi-perspective Question Asking) is a Stanford NLP method (Shao et al., NAACL 2024). Do **not** write a long article from a single prompt. Research first, then outline, then write with citations.

Official system: https://storm-project.stanford.edu/research/storm/
Paper: https://aclanthology.org/2024.naacl-long.347/
Code: https://github.com/stanford-oval/storm

This repository runs STORM **inside Cursor** (built-in LLM + web tools). Do **not** ask for OpenAI, Ollama, or any LLM API key. Do **not** prefer `python -m storm_agent analyze` for real research — that CLI is `--dry-run` only (CI / layout check).

```bash
# Offline skeleton only (fake LLM):
python3 -m storm_agent analyze "TOPIC" --dry-run
```

Execute the stages below yourself with web search / fetch. Write artifacts under `outputs/<topic-slug>/`.

## Non-negotiable rules

1. Never skip pre-writing. Never dump a report from parametric memory alone.
2. Ground every expert answer and article sentence on retrieved sources. If sources are missing, say so.
3. Filter out unreliable hosts (social media, tabloids, content farms). See `src/storm_agent/filter.py`.
4. Always include the default perspective: **Basic fact writer focusing on broadly covering the basic facts about the topic.**
5. Ask **one** question per conversation turn. Stop a perspective if the writer would say `Thank you so much for your help!`.
6. Write artifacts under `outputs/<topic-slug>/` using the filenames below. Do not leave the only copy in chat.
7. Never instruct the user to install Ollama or set `OPENAI_API_KEY` for this workflow.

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

Save `13-synthesis-brief.md`. Written decision brief — not the quick-scan entry point.

## Stage 11 — HTML briefing deck

Turn the rewritten brief into a short slide deck. One idea per slide. Save `14-briefing.html`.

GitHub Pages URL (stable after merge to `main`): `https://keithcheungmk.github.io/keith-ops/outputs/<slug>/14-briefing.html`. Cursor/GitHub **do not** render `.html` when you click the file. Locally: Chrome/Safari File → Open, or Cursor command **Simple Browser: Show**.

## Stage 12 — REVIEW.md (primary quick scan)

Write `REVIEW.md`: each stage gets 3–5 bullets + link to the full file. Include headline, Pages briefing link, source count, biggest contradiction, top findings, gaps. This is what the user reads first in Cursor/GitHub.

Optional manual polish: export to Canva/PDF for external presentations — not part of the automated pipeline.

Save `README.md` as folder index (points to `REVIEW.md` first, then Pages briefing).

## Output contract

```
outputs/<slug>/
  REVIEW.md                  ← START HERE (stage quick scan)
  README.md                  ← folder index + Pages link
  14-briefing.html           ← slide deck (open via GitHub Pages)
  00-topic.md … 13-synthesis-brief.md
```

Final user-facing answer: **point to `REVIEW.md` first**, then the GitHub Pages briefing link, biggest contradiction, source count, what peer review changed, then `13-synthesis-brief.md` / `07-report.md` for depth. Do not claim publication-ready Wikipedia quality or “PhD in minutes.”

See `docs/four-prompt-vs-storm.md`.

## Co-STORM (optional, if the user wants to steer)

If the user wants to participate: keep a hierarchical mind map of concepts, let them inject an utterance, and have a moderator raise questions about retrieved-but-unused facts. Still finish with the same artifact set.
