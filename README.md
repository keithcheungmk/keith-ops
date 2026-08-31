# keith-ops

Operations and infrastructure automation repository.

## Stanford STORM research agent

呢個 repo 內建一個跟 Stanford **STORM**（Synthesis of Topic Outlines through Retrieval and Multi-perspective Question Asking）流程嘅主題分析 agent。唔好用一條 prompt 直接寫長文：先多視角提問同檢索，再合成大綱，最後先寫有引用嘅報告。

詳細方法：[`docs/storm.md`](docs/storm.md)

### 快速開始

```bash
python -m pip install -e ".[dev]"
python -m storm_agent analyze "Your topic" --dry-run
```

真實研究需要 OpenAI-compatible key（見 `.env.example`）：

```bash
python -m storm_agent analyze "Your topic" -o outputs/your-topic
```

測試：

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

### Cursor

Ask the agent to analyse a new topic in detail, or name STORM. It should follow `.cursor/skills/storm-analysis/SKILL.md` and write artifacts under `outputs/<topic-slug>/`.

**Read `REVIEW.md` first** for a stage-by-stage quick scan. Slide deck: [GitHub Pages](https://keithcheungmk.github.io/keith-ops/outputs/cooking-fume-sensor-complaint/14-briefing.html) (after merge to `main`).
