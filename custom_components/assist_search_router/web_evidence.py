"""Bounded public HTTPS evidence for search-backed answers."""

import asyncio
import ipaddress
import json
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientSession, ClientTimeout, TCPConnector
from aiohttp.abc import AbstractResolver

HOST = re.compile(r"(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$", re.I)
WORDS = re.compile(r"[a-z0-9]{3,}", re.I)
STOP = set(
    "the and for that this with from what when where which who how why are was were does next last today tomorrow year about will can you tell please".split()
)


def public_url(url):
    try:
        p = urlsplit(url)
        return bool(
            p.scheme == "https"
            and p.hostname
            and HOST.fullmatch(p.hostname)
            and p.username is None
            and p.password is None
            and p.port in (None, 443)
        )
    except ValueError:
        return False


class PublicResolver(AbstractResolver):
    async def resolve(self, host, port=0, family=socket.AF_INET):
        infos = await asyncio.get_running_loop().getaddrinfo(
            host, port, family=family, type=socket.SOCK_STREAM
        )
        result = []
        for af, _, proto, _, address in infos:
            ip = ipaddress.ip_address(address[0])
            if not ip.is_global or ip.is_multicast or ip.is_reserved:
                raise OSError("Non-public address")
            result.append(
                dict(
                    hostname=host,
                    host=str(ip),
                    port=port,
                    family=af,
                    proto=proto,
                    flags=socket.AI_NUMERICHOST,
                )
            )
        return result

    async def close(self):
        pass


class PageText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks, self.parts, self.hidden = [], [], 0

    def flush(self):
        if self.parts:
            self.blocks.append(" ".join(self.parts)[:700])
            self.parts.clear()

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg", "nav", "footer"):
            self.hidden += 1
        if tag in ("p", "div", "li", "tr", "h1", "h2", "h3", "br", "section"):
            self.flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg", "nav", "footer"):
            self.hidden = max(0, self.hidden - 1)
        if tag in ("p", "div", "li", "tr", "h1", "h2", "h3", "section"):
            self.flush()

    def handle_data(self, data):
        if not self.hidden and (clean := " ".join(data.split())):
            self.parts.append(clean)


def page_excerpt(html, query):
    parser = PageText()
    parser.feed(html)
    parser.flush()
    terms = set(WORDS.findall(query.lower())) - STOP
    ranked = [(len(terms & set(WORDS.findall(b.lower()))), i) for i, b in enumerate(parser.blocks)]
    indices = set()
    for score, i in sorted(ranked, key=lambda x: (-x[0], x[1]))[:8]:
        if score:
            indices.update(range(max(0, i - 1), min(len(parser.blocks), i + 2)))
    return "\n".join(parser.blocks[i] for i in sorted(indices))[:4000]


PAGE_FETCH_BUDGET = 2.0


async def gather_with_budget(coroutines, timeout):
    """Keep completed fetches and cancel slow ones when the voice budget expires."""
    tasks = [asyncio.create_task(coro) for coro in coroutines]
    if not tasks:
        return
    try:
        await asyncio.wait(tasks, timeout=timeout)
    finally:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


async def enriched_context(hass, base, query):
    from . import search

    raw = await search.context(hass, base, query)
    try:
        results = json.loads(raw)
    except (ValueError, TypeError):
        return raw
    if not isinstance(results, list):
        return raw
    connector = TCPConnector(resolver=PublicResolver(), use_dns_cache=False)
    async with ClientSession(
        connector=connector, timeout=ClientTimeout(total=7), trust_env=False
    ) as session:

        async def fetch(item):
            if not isinstance(item, dict) or not public_url(item.get("url", "")):
                return
            try:
                async with session.get(
                    item["url"], allow_redirects=False, headers={"User-Agent": "Mozilla/5.0"}
                ) as resp:
                    if resp.status != 200 or resp.content_type not in ("text/html", "text/plain"):
                        return
                    data = bytearray()
                    async for chunk in resp.content.iter_chunked(16384):
                        data.extend(chunk)
                        if len(data) > 786432:
                            return
                    encoding = resp.charset or "utf-8"
                excerpt = await hass.async_add_executor_job(
                    page_excerpt, data.decode(encoding, errors="replace"), query
                )
                if excerpt:
                    item["excerpt"] = excerpt
            except (ClientError, OSError, TimeoutError, ValueError, LookupError):
                return

        await gather_with_budget((fetch(x) for x in results[:3]), PAGE_FETCH_BUDGET)
    return json.dumps(results, ensure_ascii=False)
