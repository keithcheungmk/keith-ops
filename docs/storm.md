# Stanford STORM（keith-ops 研究 agent）

STORM 全名係 **Synthesis of Topic Outlines through Retrieval and Multi-perspective Question Asking**，來自 Stanford NLP（Shao et al., NAACL 2024）。核心假設有兩條：

1. 唔同視角會問出唔同問題，覆蓋面先夠闊。
2. 有根據嘅對話先問到跟進問題，深度先夠。

官方資源：

- 專案：<https://storm-project.stanford.edu/research/storm/>
- 論文：<https://aclanthology.org/2024.naacl-long.347/>
- 程式：<https://github.com/stanford-oval/storm>
- 試用：<https://storm.genie.stanford.edu/>

後續 Co-STORM（Jiang et al., EMNLP 2024）加咗人機協作、Moderator，同動態 mind map。

## 同「直接叫模型寫長文」有咩分別

直接 prompt 通常只會問到 What / When / Where。STORM 會：

1. 睇相近 Wikipedia 頁嘅目錄，發掘 editor 視角（永遠加一個 basic fact writer）。
2. 每個視角同一位「有檢索嘅專家」模擬多輪對話。
3. 用對話紀錄 refining 大綱，然後先按 section 寫、再加 lead、去重、引用。

## 點樣跑（只用 Cursor 內建 LLM）

**唔需要** OpenAI key、Ollama、或其他 LLM API。

1. Cursor 開 `keith-ops`
2. 新 agent / 新 chat（新 topic 建議新對話）
3. 講：「用 STORM 詳細分析：〈題目〉」

Agent 跟 [`.cursor/skills/storm-analysis/SKILL.md`](../.cursor/skills/storm-analysis/SKILL.md)，用 **Cursor 提供嘅模型** + 內建 web search／fetch，產出寫入 `outputs/<slug>/`。

混成流程：論文 STORM 負責有引用嘅檢索同長文；五鏡／矛盾地圖／簡報草稿／同行評審／改寫簡報疊喺證據上面，再出 **`REVIEW.md` 快閱**同 **`14-briefing.html`**。對照見 [`docs/four-prompt-vs-storm.md`](four-prompt-vs-storm.md)。

### 點樣睇交付

1. **`REVIEW.md`** — 各 stage 3–5 行快閱（Cursor / GitHub 直接 render）
2. **GitHub Pages 簡報** — `https://keithcheungmk.github.io/keith-ops/outputs/<slug>/14-briefing.html`（merge 去 `main` 後；repo Settings → Pages → GitHub Actions）
3. **`13` / `07`** — 決策全文同有引用長文

Cursor 撳 `.html` **只會見原始碼**。本機可用 **Simple Browser: Show** 或 Chrome「打開檔案」。Canva 可選人手美化，唔係 pipeline 必做。

## Python CLI（只測骨架，唔做真研究）

```bash
python3 -m pip install -e ".[dev]"
python3 -m storm_agent analyze "Stanford STORM" --dry-run
python3 -m pytest
```

`--dry-run` 用假 LLM 檢查產物檔名。唔帶 `--dry-run` 會拒絕執行並提示去 Cursor。**唔支援**接 OpenAI／Ollama。

## 已知限制（論文編輯回饋）

STORM 係 **pre-writing** 工具，唔係出版級 Wikipedia：

- 網絡來源偏差會傳入文章（source bias transfer）
- 模型有時會把無關事實硬串埋一齊（over-association）

報告要保留引用，方便人抽查。
