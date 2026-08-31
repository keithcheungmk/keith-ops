# keith-ops

Operations and infrastructure automation repository.

## Stanford STORM research agent

呢個 repo 內建 Stanford **STORM**（Synthesis of Topic Outlines through Retrieval and Multi-perspective Question Asking）流程。**唔需要 OpenAI / Ollama / 任何 LLM API key**——真實研究用 **Cursor 內建模型**，跟 [`.cursor/skills/storm-analysis/SKILL.md`](.cursor/skills/storm-analysis/SKILL.md)。

### 點樣用（主路徑）

1. 用 Cursor 開呢個 `keith-ops` repo  
2. 開 **新 agent / 新 chat**（新 topic 建議新對話）  
3. 講：

> 用 STORM 詳細分析：〈你的題目〉

Agent 會上網檢索、多視角對話、寫 `outputs/<slug>/`。**唔使填 `.env`。**

交付先睇：`outputs/<slug>/REVIEW.md`  
簡報：GitHub Pages（merge `main` 後）或本機開 `14-briefing.html`

詳細方法：[`docs/storm.md`](docs/storm.md)

### 本機 Python（只測 pipeline 骨架）

```bash
python3 -m pip install -e ".[dev]"
python3 -m storm_agent analyze "Your topic" --dry-run
python3 -m pytest
```

`--dry-run` 用假 LLM，**唔會**做真研究。唔帶 `--dry-run` 會提示你去 Cursor 跑。

### 例子

油煙案快閱：[`outputs/cooking-fume-sensor-complaint/REVIEW.md`](outputs/cooking-fume-sensor-complaint/REVIEW.md)
