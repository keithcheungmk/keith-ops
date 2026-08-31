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

呢個 repo 嘅 `storm-agent` 跟呢個流程，但唔綁死官方 `knowledge-storm` / DSPy，方便喺 ops 環境用 OpenAI-compatible API + Wikipedia / DuckDuckGo（或 Tavily / Brave / Serper）。

## 本機執行

```bash
python -m pip install -e ".[dev]"
cp .env.example .env   # 填 OPENAI_API_KEY
python -m storm_agent analyze "AlphaFold 3" -o outputs/alphafold-3
```

無 API key 可以跑 pipeline 結構：

```bash
python -m storm_agent analyze "Stanford STORM" --dry-run
```

可選環境變數見 `.env.example`。`--strict-wiki-sources` 會跟官方 perennial sources，連 Wikipedia / arXiv 都過濾。

## Cursor agent

之後喺 Cursor 講「用 STORM 分析 XXX」或者「詳細分析一個新 topic」，agent 應該跟 `.cursor/skills/storm-analysis/SKILL.md`，產出寫入 `outputs/<slug>/`。

混成流程：論文 STORM 負責有引用嘅檢索同長文；影片嗰套五鏡／矛盾地圖／簡報草稿／同行評審／**改寫簡報**疊喺證據上面（`09`–`13`），再交 **`14-briefing.html` 簡報**（人要睇嘅主交付）。對照見 [`docs/four-prompt-vs-storm.md`](four-prompt-vs-storm.md)。四提示詞版本**唔等於** NAACL 原版，唔可以跳過上網。評審之後一定要改稿。對人講結論時先指簡報。

## 已知限制（論文編輯回饋）

STORM 係 **pre-writing** 工具，唔係出版級 Wikipedia：

- 網絡來源偏差會傳入文章（source bias transfer）
- 模型有時會把無關事實硬串埋一齊（over-association）

報告要保留引用，方便人抽查。
