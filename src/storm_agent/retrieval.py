from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Protocol

from storm_agent.filter import filter_sources, is_valid_source
from storm_agent.models import Source

USER_AGENT = "keith-ops-storm-agent/0.1 (https://github.com/keithcheungmk/keith-ops)"
WIKI_API = "https://en.wikipedia.org/w/api.php"
WIKI_REST = "https://en.wikipedia.org/api/rest_v1/page/summary/"
DDG_HTML = "https://html.duckduckgo.com/html/"


class Retriever(Protocol):
    def search(self, query: str, k: int) -> list[Source]: ...


def http_get(url: str, timeout: int = 20) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def http_post_form(url: str, data: dict[str, str], timeout: int = 20) -> bytes:
    encoded = urllib.parse.urlencode(data).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def http_post_json(url: str, payload: dict, headers: dict[str, str] | None = None, timeout: int = 20) -> dict:
    body = json.dumps(payload).encode("utf-8")
    merged = {"User-Agent": USER_AGENT, "Content-Type": "application/json"}
    if headers:
        merged.update(headers)
    request = urllib.request.Request(url, data=body, headers=merged)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def wikipedia_search(query: str, k: int = 5) -> list[Source]:
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "srlimit": str(k),
            "format": "json",
            "utf8": "1",
        }
    )
    raw = http_get(f"{WIKI_API}?{params}")
    data = json.loads(raw.decode("utf-8"))
    sources: list[Source] = []
    for hit in data.get("query", {}).get("search", []):
        title = hit.get("title") or ""
        snippet = re.sub(r"<[^>]+>", "", hit.get("snippet") or "")
        url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}"
        sources.append(Source(url=url, title=title, snippet=snippet))
    return sources


def wikipedia_toc(title_or_url: str) -> tuple[str, str, str]:
    title = title_or_url
    if title_or_url.startswith("http"):
        path = urllib.parse.urlparse(title_or_url).path
        title = urllib.parse.unquote(path.rsplit("/", 1)[-1]).replace("_", " ")
    params = urllib.parse.urlencode(
        {
            "action": "parse",
            "page": title,
            "prop": "sections",
            "format": "json",
            "redirects": "1",
        }
    )
    raw = http_get(f"{WIKI_API}?{params}")
    data = json.loads(raw.decode("utf-8"))
    parsed = data.get("parse") or {}
    page_title = parsed.get("title") or title
    page_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(page_title.replace(' ', '_'))}"
    excluded = {"See also", "Notes", "References", "External links", "Contents", "Bibliography", "Further reading"}
    lines: list[str] = []
    for section in parsed.get("sections") or []:
        heading = (section.get("line") or "").replace("&amp;", "&")
        heading = re.sub(r"<[^>]+>", "", heading).strip()
        if not heading or heading in excluded:
            continue
        level = max(int(section.get("toclevel") or 1) - 1, 0)
        lines.append(("  " * level) + heading)
    return page_title, page_url, "\n".join(lines).strip()


def wikipedia_extract(title: str, chars: int = 1200) -> str:
    encoded = urllib.parse.quote(title.replace(" ", "_"))
    try:
        raw = http_get(f"{WIKI_REST}{encoded}")
        data = json.loads(raw.decode("utf-8"))
        extract = data.get("extract") or ""
        return extract[:chars]
    except (urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError, TimeoutError):
        return ""


class _DuckDuckGoParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []
        self._capture = False
        self._current_href = ""
        self.snippets: dict[str, str] = {}
        self._snippet_for: str = ""
        self._buf: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        href = attr.get("href") or ""
        klass = attr.get("class") or ""
        if tag == "a" and "result__a" in klass and href:
            self._current_href = _unwrap_ddg(href)
            if self._current_href:
                self.links.append(self._current_href)
        if tag == "a" and "uddg=" in href:
            url = _unwrap_ddg(href)
            if url:
                self.links.append(url)
        if tag in {"a", "div"} and "result__snippet" in klass:
            self._capture = True
            self._snippet_for = self._current_href
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        if self._capture and tag in {"a", "div"}:
            snippet = " ".join("".join(self._buf).split())
            if self._snippet_for:
                self.snippets[self._snippet_for] = snippet
            self._capture = False

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buf.append(data)


def _unwrap_ddg(href: str) -> str:
    if href.startswith("//"):
        href = "https:" + href
    parsed = urllib.parse.urlparse(href)
    query = urllib.parse.parse_qs(parsed.query)
    if "uddg" in query:
        return urllib.parse.unquote(query["uddg"][0])
    if href.startswith("http"):
        return href
    return ""


def duckduckgo_search(query: str, k: int = 5) -> list[Source]:
    try:
        raw = http_post_form(DDG_HTML, {"q": query})
    except (urllib.error.URLError, TimeoutError, urllib.error.HTTPError):
        return []
    parser = _DuckDuckGoParser()
    try:
        parser.feed(raw.decode("utf-8", errors="ignore"))
    except Exception:
        return []
    sources: list[Source] = []
    seen: set[str] = set()
    for url in parser.links:
        if not url or url in seen:
            continue
        seen.add(url)
        title = urllib.parse.urlparse(url).path.rsplit("/", 1)[-1].replace("-", " ") or url
        snippet = parser.snippets.get(url, "")
        sources.append(Source(url=url, title=title or url, snippet=snippet))
        if len(sources) >= k:
            break
    return sources


def tavily_search(query: str, k: int, api_key: str) -> list[Source]:
    data = http_post_json(
        "https://api.tavily.com/search",
        {"api_key": api_key, "query": query, "max_results": k, "search_depth": "basic"},
    )
    sources: list[Source] = []
    for item in data.get("results") or []:
        sources.append(
            Source(
                url=item.get("url") or "",
                title=item.get("title") or "",
                snippet=item.get("content") or "",
            )
        )
    return sources


def brave_search(query: str, k: int, api_key: str) -> list[Source]:
    params = urllib.parse.urlencode({"q": query, "count": str(k)})
    request = urllib.request.Request(
        f"https://api.search.brave.com/res/v1/web/search?{params}",
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "X-Subscription-Token": api_key,
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))
    sources: list[Source] = []
    for item in (data.get("web") or {}).get("results") or []:
        sources.append(
            Source(
                url=item.get("url") or "",
                title=item.get("title") or "",
                snippet=item.get("description") or "",
            )
        )
    return sources


def serper_search(query: str, k: int, api_key: str) -> list[Source]:
    data = http_post_json(
        "https://google.serper.dev/search",
        {"q": query, "num": k},
        headers={"X-API-KEY": api_key},
    )
    sources: list[Source] = []
    for item in data.get("organic") or []:
        sources.append(
            Source(
                url=item.get("link") or "",
                title=item.get("title") or "",
                snippet=item.get("snippet") or "",
            )
        )
    return sources


class CompositeRetriever:
    """Wikipedia plus the first configured commercial search, else DuckDuckGo."""

    def __init__(self, *, strict_wiki_sources: bool = False) -> None:
        self.strict_wiki_sources = strict_wiki_sources
        self.tavily_key = os.getenv("TAVILY_API_KEY", "").strip()
        self.brave_key = os.getenv("BRAVE_API_KEY", "").strip()
        self.serper_key = os.getenv("SERPER_API_KEY", "").strip()

    def _web_search(self, query: str, k: int) -> list[Source]:
        try:
            if self.tavily_key:
                return tavily_search(query, k, self.tavily_key)
            if self.brave_key:
                return brave_search(query, k, self.brave_key)
            if self.serper_key:
                return serper_search(query, k, self.serper_key)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
            pass
        return duckduckgo_search(query, k)

    def search(self, query: str, k: int) -> list[Source]:
        collected: list[Source] = []
        seen: set[str] = set()
        try:
            wiki_hits = wikipedia_search(query, k=min(3, k))
            for hit in wiki_hits:
                extract = wikipedia_extract(hit.title)
                if extract:
                    hit.snippet = extract
            collected.extend(wiki_hits)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError):
            pass
        collected.extend(self._web_search(query, k))
        unique: list[Source] = []
        for source in collected:
            if not source.url or source.url in seen:
                continue
            if not is_valid_source(source.url, strict_wiki_sources=self.strict_wiki_sources):
                continue
            seen.add(source.url)
            unique.append(source)
            if len(unique) >= k:
                break
        return unique


class StaticRetriever:
    def __init__(self, sources: list[Source] | None = None) -> None:
        self.sources = sources or []

    def search(self, query: str, k: int) -> list[Source]:
        query_l = query.lower()
        ranked = sorted(
            self.sources,
            key=lambda src: _overlap(query_l, f"{src.title} {src.snippet}".lower()),
            reverse=True,
        )
        return ranked[:k]


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


def _overlap(query: str, doc: str) -> float:
    q = set(tokenize(query))
    if not q:
        return 0.0
    d = tokenize(doc)
    if not d:
        return 0.0
    hits = sum(1 for token in d if token in q)
    return hits / (len(d) ** 0.5)


def rank_sources(query: str, sources: list[Source], k: int) -> list[Source]:
    scored = sorted(
        sources,
        key=lambda src: _overlap(query, f"{src.title} {src.snippet}"),
        reverse=True,
    )
    return [src for src in scored if src.snippet][:k]


def retrieve_many(
    retriever: Retriever,
    queries: list[str],
    k: int,
    *,
    strict_wiki_sources: bool = False,
) -> list[Source]:
    collected: list[Source] = []
    seen: set[str] = set()
    for query in queries:
        try:
            hits = retriever.search(query, k)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, json.JSONDecodeError, ValueError):
            hits = []
        for hit in hits:
            if hit.url in seen:
                continue
            seen.add(hit.url)
            collected.append(hit)
    return filter_sources(collected, strict_wiki_sources=strict_wiki_sources)


def number_sources(sources: list[Source]) -> list[Source]:
    numbered: list[Source] = []
    for index, source in enumerate(sources, start=1):
        numbered.append(
            Source(url=source.url, title=source.title, snippet=source.snippet, index=index)
        )
    return numbered


def format_info(sources: list[Source], max_chars: int = 4000) -> str:
    blocks = [source.citation_block() for source in sources]
    text = "\n\n".join(blocks)
    return text[:max_chars]
