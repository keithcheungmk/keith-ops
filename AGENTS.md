# Agent instructions

This repository is `keith-ops`. For **detailed analysis of a new topic**, use the Stanford STORM workflow.

- Skill: `.cursor/skills/storm-analysis/SKILL.md`
- Method notes: `docs/storm.md`

**LLM:** Use **Cursor’s built-in model** only. Do **not** ask the user for `OPENAI_API_KEY`, Ollama, or any external LLM endpoint. Do **not** run `python -m storm_agent analyze` without `--dry-run` for real research — that CLI is an offline skeleton for CI.

Execute STORM stages yourself with web search / fetch tools, write artifacts under `outputs/<topic-slug>/`, then point the human to **`REVIEW.md` first**. See `docs/four-prompt-vs-storm.md`.
