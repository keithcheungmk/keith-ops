# 簡報 · OpenAI × Mac mini／Studio

> 喺 Cursor 撳呢個檔 → 右側 Markdown Preview 即可翻閱。  
> （GitHub Pages HTML 要 merge `main` 並喺 Repo Settings → Pages 開 GitHub Actions 先有；而家未開會 404。）

---

## 1 · 封面

**Agent 環境艦隊，唔係 inference GPU 農場。**

---

## 2 · 報道講緊咩

- *The Information*（二手轉載）：數萬部 Mac mini／Studio [1][2][3]
- 用途：強化學習 + computer-use agents [1][2]
- OpenAI／Apple 未喺本輪來源確認精確數量 [3]

---

## 3 · 點解需要「好多部電腦」

| OpenAI 官方 | RL 本質 |
|---|---|
| CUA／Operator：視覺 + RL 操作 GUI [5][6] | 同環境互動攞 reward [18] |
| Screenshot → 滑鼠鍵盤動作 [5] | 要可重置嘅瀏覽器／OS 沙盒 |
| OSWorld ~38%：仍早期 [7] | 放大靠橫向節點數 [1][8] |

---

## 4 · 係咪 inference GPU？

| 唔係（主力） | 可以有嘅例外 |
|---|---|
| 唔取代雲端 GPU 預訓練 [2][4] | Agent loop 內本地跑 policy |
| 唔係 ChatGPT 對外 serving 卡農 | Metal／MLX 類 on-box 推理 [9][10] |
| 報道分開 Mac 艦隊同 GPU lease [2][3] | 仍然係環境節點角色為主 |

信心 **8／10**：非 serving farm。

---

## 5 · 點解係 mini／Studio

- 統一記憶體：CPU／GPU／NPU 共用 [11][12]
- 桌電散熱長跑優於薄筆電 [1]
- 無螢幕鍵盤：密度同成本 [1][14]
- 統一記憶體＝「可能幫到」≠「已證購買動機」→ 信心 **6／10** [9][1]

---

## 6 · 五鏡

- **實踐者：** 要大量可重置 GUI 沙盒同隔離 [5][8]
- **學者：** RL＋統一記憶體機制可自洽 [18][11][9]
- **懷疑者：** 一手 paywall；未見 OpenAI 架構圖 [3]
- **經濟：** 買 vs Anthropic 租 AWS；Nvidia 仍霸預訓練 [1][4]
- **歷史：** 2025 agent 產品 → 2026 環境基礎設施 [5][17]

---

## 7 · 最大未解問題

**環境-only 節點 vs 本機 policy+環境 同機——比例同成本各係幾多？**

- 答唔到：唔好斷言 Apple Silicon「打贏」H100 做 agent
- Mac +29% 營收唔好當因果（CNBC：Neo／Pro）[15][16]
- 安全：RL 期間 agent 可能濫用工具 [8]

---

## 8 · 五項發現（評審後）

| # | 發現 | 信心 |
|---|---|---|
| 1 | 報道用途＝RL／computer-use 環境訓練 [1][2][3] | 8 |
| 2 | OpenAI 官方 CUA／Operator 用 RL 操作 GUI [5][6][7] | 9 |
| 3 | 非對外 inference GPU 農場；本機 policy 推理另計 [2][4] | 8 |
| 4 | 統一記憶體係合理機制，動機未證 [11][9][1] | 6 |
| 5 | Agent RL 要隔離；2026 事件係警示 [8] | 7 |

---

## 9 · 實際建議

1. 心智模型：環境艦隊，唔係換 Nvidia
2. 自建前先分清：要 macOS 保真度定任意 GUI VM
3. 預算包隔離、映像、軌跡儲存 [8]
4. 唔好用 Mac 營收飆升證明呢單 scoop [15][16]

---

## 10 · 仍缺／去邊讀

- 仍缺：*The Information* 原文、OpenAI 官方確認、env vs colocated、$/task
- 快閱：[`REVIEW.md`](REVIEW.md)
- 決策全文：[`13-synthesis-brief.md`](13-synthesis-brief.md)
- 長文：[`07-report.md`](07-report.md)
- 引用：[`08-references.md`](08-references.md)
