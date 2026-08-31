# Agent instructions

This repository is `keith-ops`. For **detailed analysis of a new topic**, use the Stanford STORM workflow.

- Skill: `.cursor/skills/storm-analysis/SKILL.md`
- Method notes: `docs/storm.md`
- Local runner: `python -m storm_agent analyze "TOPIC"`

Do not answer a deep-research request with a single ungrounded essay. Run retrieval-grounded STORM first, then the five-lens contradiction map, synthesis brief, and peer review (`docs/four-prompt-vs-storm.md`).
