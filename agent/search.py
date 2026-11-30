"""Retrieve bounded snippets and keep one copy of each learning resource."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import requests


@dataclass(frozen=True)
class Hit:
    title: str
    url: str
    snippet: str
    published: str


def url_key(url: str) -> str:
    """Strip fragments and common trackers while preserving content IDs."""
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme not in {"http", "https"} or not host or parts.username is not None:
        return ""
    if any(c.isspace() or ord(c) < 32 for c in url):
        return ""
    if ":" in host:
        host = f"[{host}]"
    if port is not None and (parts.scheme, port) not in {("https", 443), ("http", 80)}:
        host = f"{host}:{port}"
    query = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
             if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid"}]
    return urlunsplit(("", host, parts.path.rstrip("/"), urlencode(query), ""))


def duplicate_title(a: str, b: str) -> bool:
    """Protect numbered lessons and match minor spelling or punctuation edits."""
    if a == b:
        return True
    if min(len(a), len(b)) < 24 or re.findall(r"\d+", a) != re.findall(r"\d+", b):
        return False
    return SequenceMatcher(None, a, b).ratio() >= 0.94


def unique(hits: list[Hit]) -> list[Hit]:
    """Prefer the copy with more snippet evidence."""
    kept: list[Hit] = []
    urls: set[str] = set()
    titles: list[str] = []
    for hit in sorted(hits, key=lambda h: len(h.snippet), reverse=True):
        key = url_key(hit.url)
        title = " ".join(re.findall(r"\w+", hit.title.casefold()))
        if not key or not title or key in urls:
            continue
        urls.add(key)
        if any(duplicate_title(title, old) for old in titles):
            continue
        titles.append(title)
        kept.append(hit)
    return kept


class SearchError(RuntimeError):
    """A search provider failure with a printable diagnostic."""


def search(key: str, query: str) -> list[Hit]:
    """Fetch at most five Tavily results for one query."""
    try:
        response = requests.post(
            "https://api.tavily.com/search", headers={"Authorization": f"Bearer {key}"},
            json={"query": query, "search_depth": "basic", "max_results": 5},
            timeout=(5, 25),
        )
        if response.status_code in {401, 403}:
            raise SearchError("Tavily rejected access. Check TAVILY_API_KEY.")
        if response.status_code in {429, 432, 433}:
            raise SearchError("Tavily rate or usage limit reached. Check quota and retry later.")
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise SearchError(f"Tavily request failed ({type(exc).__name__}).") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
        raise SearchError("Tavily returned an unexpected response.")
    hits = []
    for row in payload["results"][:5]:
        if not isinstance(row, dict):
            continue
        title, url, snippet = (row.get(k) for k in ("title", "url", "content"))
        if all(isinstance(v, str) and v.strip() for v in (title, url, snippet)):
            hits.append(Hit(title.strip()[:300], url.strip(), snippet.strip()[:1200],
                            str(row.get("published_date") or "")[:60]))
    return hits
