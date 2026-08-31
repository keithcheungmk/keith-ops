"""Self-contained HTML briefing deck. No CDN, no extra packages."""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Card:
    label: str
    text: str


@dataclass
class Slide:
    title: str
    layout: str = "bullets"
    kicker: str = ""
    subtitle: str = ""
    bullets: list[str] = field(default_factory=list)
    left_title: str = ""
    left: list[str] = field(default_factory=list)
    right_title: str = ""
    right: list[str] = field(default_factory=list)
    headers: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    cards: list[Card] = field(default_factory=list)
    footnote: str = ""
    highlight: str = ""


def _esc(text: str) -> str:
    return html.escape(text or "", quote=True)


def _slide_from_dict(raw: dict[str, Any]) -> Slide | None:
    title = str(raw.get("title") or "").strip()
    layout = str(raw.get("layout") or "bullets").strip().lower()
    if layout not in {"title", "bullets", "split", "table", "cards"}:
        layout = "bullets"
    if not title and layout != "title":
        return None
    cards: list[Card] = []
    for item in raw.get("cards") or []:
        if isinstance(item, dict):
            label = str(item.get("label") or "").strip()
            text = str(item.get("text") or "").strip()
            if label or text:
                cards.append(Card(label=label, text=text))
        elif isinstance(item, str) and item.strip():
            cards.append(Card(label="", text=item.strip()))
    rows: list[list[str]] = []
    for row in raw.get("rows") or []:
        if isinstance(row, list):
            rows.append([str(cell) for cell in row])
        elif isinstance(row, str):
            rows.append([row])
    return Slide(
        title=title or str(raw.get("subtitle") or "Briefing"),
        layout=layout,
        kicker=str(raw.get("kicker") or "").strip(),
        subtitle=str(raw.get("subtitle") or "").strip(),
        bullets=[str(item).strip() for item in (raw.get("bullets") or []) if str(item).strip()],
        left_title=str(raw.get("left_title") or "").strip(),
        left=[str(item).strip() for item in (raw.get("left") or []) if str(item).strip()],
        right_title=str(raw.get("right_title") or "").strip(),
        right=[str(item).strip() for item in (raw.get("right") or []) if str(item).strip()],
        headers=[str(item).strip() for item in (raw.get("headers") or []) if str(item).strip()],
        rows=rows,
        cards=cards,
        footnote=str(raw.get("footnote") or "").strip(),
        highlight=str(raw.get("highlight") or "").strip(),
    )


def _extract_json_object(raw: str) -> dict[str, Any] | None:
    text = raw.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        text = fenced.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def parse_briefing_payload(raw: str) -> tuple[str, list[Slide]]:
    data = _extract_json_object(raw) or {}
    headline = str(data.get("headline") or "").strip()
    slides: list[Slide] = []
    for item in data.get("slides") or []:
        if not isinstance(item, dict):
            continue
        slide = _slide_from_dict(item)
        if slide:
            slides.append(slide)
    return headline, slides


def fallback_slides(topic: str, brief: str, peer_review: str = "") -> list[Slide]:
    lines = [line.strip(" -*") for line in brief.splitlines() if line.strip()]
    bullets = [line for line in lines if line][:8]
    slides = [
        Slide(
            layout="title",
            kicker="STORM briefing",
            title=topic,
            subtitle=bullets[0] if bullets else "Research briefing",
            footnote="Open this file in a browser. Working papers are 00–13.",
        ),
        Slide(
            layout="bullets",
            kicker="Decision brief",
            title="Findings",
            bullets=bullets[:6] or ["No brief text was available."],
        ),
    ]
    if "What changed" in brief or peer_review:
        changed = [
            line
            for line in lines
            if line.startswith("-") or "changed" in line.lower() or "改" in line
        ]
        slides.append(
            Slide(
                layout="bullets",
                kicker="Peer review",
                title="What changed",
                bullets=(changed or ["Peer review findings were applied to the brief."])[:6],
            )
        )
    return slides


def _list_html(items: list[str]) -> str:
    if not items:
        return ""
    lis = "".join(f"<li>{_esc(item)}</li>" for item in items)
    return f"<ul>{lis}</ul>"


def _render_body(slide: Slide) -> str:
    if slide.layout == "title":
        sub = f'<p class="lede">{_esc(slide.subtitle)}</p>' if slide.subtitle else ""
        return sub
    if slide.layout == "split":
        left_h = f"<h3>{_esc(slide.left_title)}</h3>" if slide.left_title else ""
        right_h = f"<h3>{_esc(slide.right_title)}</h3>" if slide.right_title else ""
        return (
            '<div class="split">'
            f'<div class="panel panel-a">{left_h}{_list_html(slide.left)}</div>'
            f'<div class="panel panel-b">{right_h}{_list_html(slide.right)}</div>'
            "</div>"
        )
    if slide.layout == "table":
        head = ""
        if slide.headers:
            cells = "".join(f"<th>{_esc(h)}</th>" for h in slide.headers)
            head = f"<thead><tr>{cells}</tr></thead>"
        body_rows = []
        for row in slide.rows:
            cells = "".join(f"<td>{_esc(cell)}</td>" for cell in row)
            body_rows.append(f"<tr>{cells}</tr>")
        return f'<table class="findings">{head}<tbody>{"".join(body_rows)}</tbody></table>'
    if slide.layout == "cards":
        parts = []
        for card in slide.cards:
            label = f"<h3>{_esc(card.label)}</h3>" if card.label else ""
            parts.append(f'<article class="card">{label}<p>{_esc(card.text)}</p></article>')
        return f'<div class="cards">{"".join(parts)}</div>'
    highlight = (
        f'<p class="highlight">{_esc(slide.highlight)}</p>' if slide.highlight else ""
    )
    return highlight + _list_html(slide.bullets)


def _render_slide(slide: Slide, index: int, total: int) -> str:
    kicker = f'<p class="kicker">{_esc(slide.kicker)}</p>' if slide.kicker else ""
    title = f"<h1>{_esc(slide.title)}</h1>"
    subtitle = ""
    if slide.layout != "title" and slide.subtitle:
        subtitle = f'<p class="sub">{_esc(slide.subtitle)}</p>'
    foot = f'<p class="foot">{_esc(slide.footnote)}</p>' if slide.footnote else ""
    kind = "title-slide" if slide.layout == "title" else f"layout-{slide.layout}"
    active = " active" if index == 0 else ""
    return (
        f'<section class="slide {kind}{active}" data-index="{index}" aria-label="Slide {index + 1} of {total}">'
        '<div class="inner">'
        f"{kicker}{title}{subtitle}{_render_body(slide)}{foot}"
        "</div></section>"
    )


def render_html(
    topic: str,
    slides: list[Slide],
    *,
    headline: str = "",
    lang: str = "zh-Hant",
) -> str:
    if not slides:
        slides = fallback_slides(topic, headline or topic)
    total = len(slides)
    body = "".join(_render_slide(slide, i, total) for i, slide in enumerate(slides))
    title = _esc(topic)
    lede = _esc(headline or topic)
    return f"""<!DOCTYPE html>
<html lang="{_esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<script>document.documentElement.classList.add("js");</script>
<style>
:root {{
  --bg: #10141c;
  --panel: #1a2230;
  --text: #f4efe6;
  --muted: #9aa3b2;
  --accent: #e4b06a;
  --accent-2: #7eb8d4;
  --line: rgba(244,239,230,.12);
  --shadow: 0 18px 50px rgba(0,0,0,.35);
}}
* {{ box-sizing: border-box; }}
html, body {{
  margin: 0; background: var(--bg); color: var(--text);
  font-family: "Noto Sans TC", "PingFang TC", "Microsoft JhengHei", ui-sans-serif, system-ui, sans-serif;
}}
.slide {{
  display: flex; position: relative; min-height: 100vh;
  padding: 6vh 7vw 10vh;
}}
html:not(.js) nav.hud, html:not(.js) .progress {{ display: none; }}
html:not(.js) .slide {{ border-bottom: 1px solid var(--line); }}
html.js, html.js body {{ height: 100%; }}
html.js .deck {{ height: 100%; position: relative; overflow: hidden; }}
html.js .slide {{
  position: absolute; inset: 0; display: none; min-height: 0;
}}
html.js .slide.active {{ display: flex; }}
.inner {{
  margin: auto 0; width: 100%; max-width: 1100px;
}}
.kicker {{
  margin: 0 0 1rem; letter-spacing: .18em; text-transform: uppercase;
  font-size: .78rem; color: var(--accent); font-weight: 600;
}}
h1 {{
  margin: 0 0 1.2rem; font-size: clamp(1.8rem, 4.2vw, 3.1rem);
  line-height: 1.2; font-weight: 700;
}}
.title-slide h1 {{ font-size: clamp(2.1rem, 5vw, 3.6rem); max-width: 18ch; }}
.lede {{
  font-size: clamp(1.15rem, 2.4vw, 1.7rem); line-height: 1.45;
  color: var(--accent); max-width: 34ch; margin: 0;
}}
.sub {{ color: var(--muted); margin: -.4rem 0 1.4rem; font-size: 1.05rem; }}
ul {{ margin: 0; padding: 0; list-style: none; }}
li {{
  position: relative; padding: .45rem 0 .45rem 1.4rem;
  font-size: clamp(1rem, 1.8vw, 1.28rem); line-height: 1.45;
  border-bottom: 1px solid var(--line);
}}
li:last-child {{ border-bottom: 0; }}
li::before {{
  content: ""; position: absolute; left: 0; top: 1.05em;
  width: .55rem; height: .55rem; border-radius: 50%; background: var(--accent);
}}
.split {{ display: grid; grid-template-columns: 1fr 1fr; gap: 1.4rem; margin-top: .4rem; }}
.panel {{
  background: var(--panel); border-radius: 16px; padding: 1.2rem 1.3rem;
  box-shadow: var(--shadow); min-height: 12rem;
}}
.panel h3 {{ margin: 0 0 .8rem; font-size: 1.05rem; letter-spacing: .04em; }}
.panel-a h3 {{ color: var(--accent); }}
.panel-b h3 {{ color: var(--accent-2); }}
.panel li {{ font-size: 1.02rem; border-bottom-color: transparent; padding-left: 1.15rem; }}
.cards {{
  display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: .9rem;
}}
.card {{
  background: var(--panel); border-radius: 14px; padding: 1rem 1.05rem;
  min-height: 8.5rem;
}}
.card h3 {{ margin: 0 0 .45rem; font-size: .92rem; color: var(--accent); }}
.card p {{ margin: 0; color: var(--text); font-size: .95rem; line-height: 1.4; }}
table.findings {{
  width: 100%; border-collapse: collapse; font-size: 1.05rem;
}}
table.findings th, table.findings td {{
  text-align: left; padding: .7rem .6rem; border-bottom: 1px solid var(--line);
  vertical-align: top;
}}
table.findings th {{ color: var(--muted); font-weight: 600; font-size: .85rem; }}
table.findings td:last-child, table.findings th:last-child {{
  text-align: center; width: 4.5rem; color: var(--accent); font-weight: 700;
}}
.highlight {{
  font-size: clamp(1.15rem, 2.3vw, 1.65rem); line-height: 1.4;
  color: var(--accent); margin: 0 0 1.2rem; max-width: 38ch;
}}
.foot {{
  margin: 1.4rem 0 0; color: var(--muted); font-size: .85rem;
}}
nav.hud {{
  position: fixed; left: 0; right: 0; bottom: 0;
  display: flex; align-items: center; justify-content: space-between;
  padding: .7rem 1.2rem 1rem; background: linear-gradient(transparent, rgba(16,20,28,.92));
  font-size: .9rem; color: var(--muted);
}}
nav.hud button {{
  background: var(--panel); color: var(--text); border: 1px solid var(--line);
  border-radius: 999px; padding: .4rem .9rem; cursor: pointer; font: inherit;
}}
nav.hud button:disabled {{ opacity: .35; cursor: default; }}
.progress {{
  position: fixed; top: 0; left: 0; height: 3px; background: var(--accent);
  width: 0; z-index: 2;
}}
@media (max-width: 800px) {{
  .split, .cards {{ grid-template-columns: 1fr; }}
  .slide {{ padding: 5vh 6vw 12vh; }}
  h1 {{ font-size: 1.7rem; }}
}}
@media print {{
  html, body, .deck {{ height: auto; background: #fff; color: #111; }}
  nav.hud, .progress {{ display: none; }}
  .slide {{
    position: relative; display: flex !important; height: 100vh;
    page-break-after: always; break-after: page; padding: 12mm;
    color: #111;
  }}
  .panel, .card, nav.hud button {{ background: #f4f1ea; box-shadow: none; }}
  .kicker, .lede, .highlight, .panel-a h3, .card h3, table.findings td:last-child {{ color: #8a5a12; }}
}}
</style>
</head>
<body>
<div class="progress" id="progress"></div>
<main class="deck" id="deck" data-headline="{lede}">
{body}
</main>
<nav class="hud" aria-label="Slide controls">
  <button type="button" id="prev">上一頁</button>
  <span id="pos">1 / {total}</span>
  <button type="button" id="next">下一頁</button>
</nav>
<script>
(function () {{
  const slides = Array.from(document.querySelectorAll(".slide"));
  const pos = document.getElementById("pos");
  const prev = document.getElementById("prev");
  const next = document.getElementById("next");
  const bar = document.getElementById("progress");
  let i = 0;
  function show(n) {{
    i = Math.max(0, Math.min(slides.length - 1, n));
    slides.forEach((s, j) => s.classList.toggle("active", j === i));
    pos.textContent = (i + 1) + " / " + slides.length;
    prev.disabled = i === 0;
    next.disabled = i === slides.length - 1;
    bar.style.width = ((i + 1) / slides.length * 100) + "%";
    try {{ history.replaceState(null, "", "#" + (i + 1)); }} catch (err) {{}}
  }}
  document.addEventListener("keydown", function (e) {{
    if (["ArrowRight", "PageDown", " ", "Enter"].includes(e.key)) {{
      e.preventDefault(); show(i + 1);
    }} else if (["ArrowLeft", "PageUp", "Backspace"].includes(e.key)) {{
      e.preventDefault(); show(i - 1);
    }} else if (e.key === "Home") show(0);
    else if (e.key === "End") show(slides.length - 1);
  }});
  prev.addEventListener("click", function (e) {{ e.stopPropagation(); show(i - 1); }});
  next.addEventListener("click", function (e) {{ e.stopPropagation(); show(i + 1); }});
  document.getElementById("deck").addEventListener("click", function (e) {{
    if (e.target.closest("button, a, nav")) return;
    show(e.clientX > window.innerWidth * 0.35 ? i + 1 : i - 1);
  }});
  let touchX = null;
  document.addEventListener("touchstart", function (e) {{
    touchX = e.changedTouches[0].clientX;
  }});
  document.addEventListener("touchend", function (e) {{
    if (touchX == null) return;
    const dx = e.changedTouches[0].clientX - touchX;
    if (Math.abs(dx) > 40) show(i + (dx < 0 ? 1 : -1));
    touchX = null;
  }});
  const fromHash = parseInt(String(location.hash || "").slice(1), 10);
  show(fromHash ? fromHash - 1 : 0);
}})();
</script>
</body>
</html>
"""


def readme_markdown(
    topic: str,
    *,
    headline: str,
    slide_titles: list[str],
    extra_summary: str = "",
    preview_url: str = "",
) -> str:
    titles = "\n".join(
        f"{i}. {title}" for i, title in enumerate(slide_titles, start=1)
    )
    extra = f"\n{extra_summary.strip()}\n" if extra_summary.strip() else ""
    preview = ""
    if preview_url:
        preview = f"**[▶ 喺瀏覽器打開簡報（真網頁）]({preview_url})**\n\n"
    return (
        f"# 請先開簡報\n\n"
        f"{preview}"
        f"GitHub 同 Cursor 入面撳 `.html` **只會見到原始碼，唔會變成網頁**。"
        f"請用上面嘅預覽連結，或下載後用 Chrome / Safari「打開檔案」。\n\n"
        f"本地檔案：[14-briefing.html](14-briefing.html)（左右鍵或點擊翻頁；列印可出 PDF）。\n\n"
        f"## 一句結論\n\n{headline or topic}\n"
        f"{extra}"
        f"## 投影片目錄\n\n{titles}\n\n"
        f"## 附錄（工作稿，唔係主交付）\n\n"
        f"- [`13-synthesis-brief.md`](13-synthesis-brief.md) — 評審後決策簡報\n"
        f"- [`07-report.md`](07-report.md) — 有引用長文\n"
        f"- [`10-contradiction-map.md`](10-contradiction-map.md) — 矛盾地圖\n"
        f"- [`09-five-lenses.md`](09-five-lenses.md) — 五鏡掃描\n"
        f"- `00`–`12` — 檢索、對話、大綱、草稿、評審\n"
    )


def cooking_fume_slides() -> tuple[str, list[Slide]]:
    headline = "感應器可以量油煙相關污染物；除非法律已寫明污染物、方法、採樣點同數字上限，否則唔可以單憑感應器判定投訴成立。"
    slides = [
        Slide(
            layout="title",
            kicker="STORM 決策簡報",
            title="食肆油煙投訴同感應器",
            subtitle="量度同判定係兩件事。感應器做前者；法律先做後者。",
            footnote="評審後改寫 · 附錄 00–13 係工作稿，唔係你要讀嘅主交付",
        ),
        Slide(
            layout="split",
            kicker="問題拆開",
            title="同一句題目，兩種行為",
            left_title="量度",
            left=[
                "計量學：濃度、時段、距離梯度",
                "感應器同 ESP 賣嘅係呢樣",
                "低成本 PM 錶可以畫圖，唔等於罪名",
            ],
            right_title="判定",
            right=[
                "法律言語行為：滋擾成唔成立、超標可唔可以罰",
                "投訴人要嘅係「空氣好返」，唔只係一個數字",
                "無條文寫死方法同限值，錶唔能單獨定罪",
            ],
            footnote="隱藏關聯：把量度產品當成判定產品，係範疇錯誤",
        ),
        Slide(
            layout="bullets",
            kicker="香港",
            title="人員滋擾，唔係化學上限",
            bullets=[
                "APCO Cap. 311 s.10：地點、時間、可見油煙、厭惡性氣味、感官影響，再加廚房設備檢查 [1]",
                "2026 年 6 月 10 日立法會：環保署仍拒絕氣味濃度上限 [3]",
                "窗口一塊 PM 錶嘅高峰，判定唔到第 10 條滋擾",
            ],
            footnote="信心 9／10",
        ),
        Slide(
            layout="bullets",
            kicker="內地",
            title="煙道限值同在線儀係制度，唔係已核案例",
            bullets=[
                "法定油煙係濾筒＋紅外油分（mg/m³），要有指定方法同採樣點 [18][20]",
                "團體標準容許光散射在線監測 [17][18]",
                "本輪無「純靠在線儀定罪」嘅判決書 → 信心由 8 降到 6",
            ],
            footnote="評審：制度存在 ≠ 已證明可以檢控",
        ),
        Slide(
            layout="split",
            kicker="儀器",
            title="量得到咩、量唔到咩",
            left_title="可以",
            left=[
                "公民科學 PM 梯度：50 m 內 36.9 vs 遠處 13.0 µg/m³ [4]",
                "工況同距離對比，用作倡議或線索",
            ],
            right_title="唔可以互相替代",
            right=[
                "油煙紅外 ≠ PM2.5 光散射 ≠ 氣味嗅覺單位 [5][13][18][20]",
                "光學低成本計喺 RH>70% 同油霧下失效 [16][2]",
                "WHO 指引 µg/m³ 唔係罰款線 [10]",
            ],
        ),
        Slide(
            layout="cards",
            kicker="五鏡速覽",
            title="同一堆證據，五個唔同意見",
            cards=[
                Card("實踐者", "投訴多數係未開機、極板油垢、排氣口對巷 [2][22]"),
                Card("學者", "三個量唔能互換；WHO 唔係法律標準 [10][18]"),
                Card("懷疑者", "無條文就無罪名：Ohio BBQ；香港無氣味上限 [3][4]"),
                Card("經濟學家", "邊個賣錶、邊個賣 ESP——本輪零成本數據"),
                Card("歷史學家", "滋擾用人鼻、排放用煙道，並行早過 IoT [1]"),
            ],
        ),
        Slide(
            layout="bullets",
            kicker="矛盾地圖",
            title="會改變決定嘅一條問題",
            highlight="呢個管轄區嘅法律測試，係「煙道濃度超標」定「受體滋擾」？",
            bullets=[
                "答「煙道超標」：感應器可以做決定器，但要法定方法同點位",
                "答「受體滋擾」：感應器最多係佐證；人員評估先係測試",
                "答唔到：佈點無意義，亦唔好對客戶承諾「裝表即定罪」",
            ],
            footnote="重疊（穩健）：混合物本質、高濕光學偽差、未開機／油垢",
        ),
        Slide(
            layout="table",
            kicker="評審後",
            title="五項發現",
            headers=["#", "發現", "信心"],
            rows=[
                ["1", "香港 APCO s.10 係人員滋擾＋設備檢查，唔係化學上限 [1][3]", "9"],
                ["2", "油煙／PM2.5／氣味唔能互相替代 [5][13][18][20]", "9"],
                ["3", "光散射低成本計 RH>70% 同油霧下不可靠 [16][2]", "8"],
                ["4", "公民科學 PM 梯度有倡議價值，但常無執法權 [4]", "8"],
                ["5", "內地有煙道限值同在線儀制度；「超標即可處罰」未核案例 [17][18]", "6"],
            ],
            footnote="未列入前五：ESP／在線儀成本同誰付費——推論，零成本數據",
        ),
        Slide(
            layout="bullets",
            kicker="Peer review",
            title="評審逼改咗咩",
            bullets=[
                "內地在線儀信心 8 → 6：有標準，無檢控案例",
                "經濟／成本唔再當發現：標書價、合規開支、安裝率係缺口",
                "加入第六角：投訴人／住戶同職業衛生；法律不成立，暴露都可以仍然在",
                "建議擴出檢控：排氣口位置／高度、高峰時段，唔暗示裝表就解決投訴",
            ],
        ),
        Slide(
            layout="bullets",
            kicker="行動",
            title="實際建議",
            bullets=[
                "立案先寫法律問題（滋擾 vs 煙道限值）",
                "香港投訴包：工況（風機／ESP）＋受體時序梯度＋人員評估；唔好只交窗口 PM",
                "數字執法要先有法定方法同採樣點；未見判決書前唔承諾「裝表即定罪」",
                "唔好用 WHO µg/m³ 當罰款線",
                "並行非檢控：排氣口遠離敏感點、加高／導向屋頂、高峰清洗同營業時段",
            ],
            footnote="即使法庭未判「空氣污染存在」，住戶同廚房工人都可能已經暴露 [2][22]",
        ),
        Slide(
            layout="bullets",
            kicker="證據邊界",
            title="仍缺、同埋去邊抽查",
            bullets=[
                "仍缺：在線儀處罰案例、設備標書價、住戶症狀／沾污紀錄",
                "22 條來源見 08-references.md",
                "決策文字見 13-synthesis-brief.md；長文見 07-report.md",
            ],
            footnote="STORM 係 pre-writing 工具，唔係出版級判決書。簡報唔取代法律意見。",
        ),
    ]
    return headline, slides
