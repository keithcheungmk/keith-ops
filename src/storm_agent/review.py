"""Stage-by-stage REVIEW.md for quick scanning in Cursor / GitHub."""

from __future__ import annotations


def review_header(topic: str, *, headline: str, briefing_url: str, source_count: int) -> str:
    return (
        f"# 快閱 · {topic}\n\n"
        f"> **一句結論：** {headline}\n>\n"
        f"> **簡報（GitHub Pages）：** [{briefing_url}]({briefing_url})\n>\n"
        f"> **來源數：** {source_count} · 全文見 `00`–`14`\n\n"
        "---\n\n"
    )


def wrap_review(body: str, topic: str, *, headline: str, briefing_url: str, source_count: int) -> str:
    return review_header(
        topic,
        headline=headline,
        briefing_url=briefing_url,
        source_count=source_count,
    ) + body.strip() + "\n"


def fallback_review_body(topic: str, source_count: int, perspective_count: int) -> str:
    return f"""## Stage 1 — 相關頁面
- 已列出相近 Wikipedia / 手冊頁目錄
- 全文 → [`01-related-articles.md`](01-related-articles.md)

## Stage 2 — 視角
- {perspective_count} 個檢索視角（含 basic fact writer）
- 全文 → [`02-perspectives.md`](02-perspectives.md)

## Stage 3 — 檢索對話
- 每視角多輪問答，附 search queries 同引用
- 全文 → [`03-conversations.md`](03-conversations.md) · [`04-sources.json`](04-sources.json)（{source_count} 條）

## Stage 4 — 大綱
- 草稿大綱 + 用對話 refine 後大綱
- 全文 → [`05-outline.md`](05-outline.md)

## Stage 5 — 長文
- 按 section 寫、去重、加 lead
- 全文 → [`06-article.md`](06-article.md) · [`07-report.md`](07-report.md) · [`08-references.md`](08-references.md)

## Stage 6 — 五鏡
- 實踐者 / 學者 / 懷疑者 / 經濟 / 歷史（只基於已檢索證據）
- 全文 → [`09-five-lenses.md`](09-five-lenses.md)

## Stage 7 — 矛盾地圖
- 重疊 = 穩健；空白 = 盲區；最大矛盾 + 解題問題
- 全文 → [`10-contradiction-map.md`](10-contradiction-map.md)

## Stage 8–10 — 決策簡報
- 草稿 → 評審 → 改寫（必須有 `What changed`）
- 全文 → [`11-synthesis-brief-draft.md`](11-synthesis-brief-draft.md) · [`12-peer-review.md`](12-peer-review.md) · [`13-synthesis-brief.md`](13-synthesis-brief.md)

## Stage 11 — 簡報
- HTML 翻頁簡報（Cursor 撳 `.html` 只見原始碼，請用上面 Pages 連結）
- 全文 → [`14-briefing.html`](14-briefing.html) · 索引 → [`README.md`](README.md)

## 主題
{topic}
"""


def cooking_fume_review_body() -> str:
    return """## Stage 1 — 相關頁面
- 室內空氣質量、採樣器、油煙控制、滋擾法、光散射監測等相近頁/手冊
- 全文 → [`01-related-articles.md`](01-related-articles.md)

## Stage 2 — 視角
- Basic fact writer；執法（滋擾 vs 數字限值）；氣溶膠/感應器科學；餐廳 ESP 實務
- 全文 → [`02-perspectives.md`](02-perspectives.md)

## Stage 3 — 檢索對話（重點）
- **混合物：** 油煙 ≠ 單一 PM2.5；含 VOC、PAH、氣味 [5][6][7]
- **香港：** APCO s.10 人員滋擾 + 設備檢查；2026 LCQ 仍無氣味濃度上限 [1][3]
- **美國：** AirBeam 有 PM 梯度但 Ohio 無食肆爐具管轄；感應器非 FRM [4]
- **內地：** 煙道 mg/m³ + 在線儀制度 [17][18][19]
- 全文 → [`03-conversations.md`](03-conversations.md) · **22 條來源** → [`04-sources.json`](04-sources.json)

## Stage 4 — 大綱
- 法律測試 → 指標配對 → 能否單靠感應器定罪 → 設備/工況 → 實務協議
- 全文 → [`05-outline.md`](05-outline.md)

## Stage 5 — 有引用長文
- 百科式報告 + lead；引用見 [`08-references.md`](08-references.md)
- 全文 → [`07-report.md`](07-report.md)

## Stage 6 — 五鏡速覽
- 實踐者：未開機、油垢、排氣幾何 [2][22]
- 學者：三個量唔互換；WHO 非法律線 [10][18]
- 懷疑者：無條文就無罪名 [3][4]
- 經濟：本輪零成本數據（缺口）
- 歷史：滋擾用人鼻、排放用煙道並行
- 全文 → [`09-five-lenses.md`](09-five-lenses.md)

## Stage 7 — 最大矛盾
- **問題：** 管轄區測「煙道超標」定「受體滋擾」？答咗先決定感應器角色
- 全文 → [`10-contradiction-map.md`](10-contradiction-map.md)

## Stage 8–9 — 草稿與評審
- 評審逼：降內地在線儀信心、成本當缺口、加住戶/職衛、擴非檢控建議
- 全文 → [`11-synthesis-brief-draft.md`](11-synthesis-brief-draft.md) · [`12-peer-review.md`](12-peer-review.md)

## Stage 10 — 決策簡報（改寫後）
- **Top 發現（信心）：** 香港滋擾非化學上限 **9**；三量唔互換 **9**；光學高濕失效 **8**；公民科學無執法權 **8**；內地在線儀制度 **6**（無檢控案例）
- **Top 3 建議：** 立案先寫法律問題；香港包 = 工況 + 梯度 + 人員評估；唔承諾「裝表即定罪」
- 全文 → [`13-synthesis-brief.md`](13-synthesis-brief.md)

## Stage 11 — HTML 簡報
- 11 頁繁中簡報；用 README 頂部 **GitHub Pages** 連結開（唔好喺 Cursor 撳 `.html`）
- 全文 → [`14-briefing.html`](14-briefing.html)

## 仍缺證據
- 在線儀處罰判決書、ESP/監測標書價、住戶症狀/沾污紀錄
"""
