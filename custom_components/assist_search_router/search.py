"""Answer explicit web searches through a user-hosted SearXNG instance."""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from typing import Any

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession

BING_BASE = "https://www.bing.com"


def _plain(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", value)).split())


async def context(hass, base, query):
    """Collect relevant public snippets for a spoken answer."""
    import asyncio
    import json
    import re

    if not query.strip() or len(query) > 300:
        return "No search results available."
    if base != BING_BASE:
        try:
            async with async_get_clientsession(hass).get(
                base.rstrip("/") + "/search",
                params={"q": query, "format": "json"},
                timeout=ClientTimeout(total=5),
                allow_redirects=False,
            ) as resp:
                if resp.status != 200:
                    return "Search is unavailable."
                data = bytearray()
                async for chunk in resp.content.iter_chunked(16384):
                    data.extend(chunk)
                    if len(data) > 524288:
                        return "Search response was too large."
                payload = json.loads(data)
            if not isinstance(payload, dict) or not isinstance(payload.get("results"), list):
                return "Search is unavailable."
            items = [
                {
                    "title": _plain(x.get("title"))[:250],
                    "content": _plain(x.get("content"))[:900],
                    "url": _plain(x.get("url"))[:450],
                }
                for x in payload.get("results", [])[:5]
                if isinstance(x, dict)
            ]
            return (
                json.dumps(items, ensure_ascii=False)
                if items
                else "No relevant search results found."
            )
        except (ClientError, TimeoutError, ValueError, TypeError):
            return "Search is unavailable."
    stop = set(
        "a an the is are was were do does did what when where who why how which can could would will be of to in on at for from about me tell find out search look up please".split()
    )
    words = [w.lower() for w in re.findall(r"[A-Za-z0-9]+", query) if w.lower() not in stop]
    if not words:
        return "No search results available."

    async def feed(url, params, news):
        try:
            async with async_get_clientsession(hass).get(
                url,
                params=params,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=ClientTimeout(total=12),
                allow_redirects=False,
            ) as resp:
                if resp.status != 200:
                    return []
                data = bytearray()
                async for chunk in resp.content.iter_chunked(16384):
                    data.extend(chunk)
                    if len(data) > 524288:
                        return []
            root = ET.fromstring(data)
            return [
                {
                    "title": _plain(x.findtext("title"))[:250],
                    "content": _plain(x.findtext("description"))[:700] if not news else "",
                    "date": _plain(x.findtext("pubDate"))[:80],
                    "url": _plain(x.findtext("link"))[:450],
                    "news": news,
                }
                for x in root.findall(".//item")[:10]
            ]
        except (ClientError, TimeoutError, ValueError, ET.ParseError):
            return []

    batches = await asyncio.gather(
        feed(BING_BASE + "/search", {"q": " ".join(words), "format": "rss"}, False),
        feed(
            "https://news.google.com/rss/search",
            {"q": query, "hl": "en-US", "gl": "US", "ceid": "US:en"},
            True,
        ),
    )
    ranked = []
    for item in (x for batch in batches for x in batch):
        title = item["title"].lower()
        body = item["content"].lower()
        score = sum(
            2
            if re.search(r"\b" + re.escape(w) + r"\b", title)
            else 1
            if re.search(r"\b" + re.escape(w) + r"\b", body)
            else 0
            for w in set(words)
        )
        if score:
            ranked.append((score, item["news"], item))
    ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return (
        json.dumps([x[2] for x in ranked[:5]], ensure_ascii=False)
        if ranked
        else "No relevant public search results found."
    )
