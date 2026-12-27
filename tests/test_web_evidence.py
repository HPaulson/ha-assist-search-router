"""Tests for bounded public search evidence."""

from custom_components.assist_search_router.web_evidence import page_excerpt, public_url


def test_public_urls_only():
    assert public_url("https://example.com/page?q=one")
    for url in (
        "http://example.com/",
        "https://127.0.0.1/",
        "https://[::1]/",
        "https://localhost/",
        "https://example.com:8080/",
        "https://user@example.com/",
        "https://example.com@127.0.0.1/",
        "file:///etc/passwd",
    ):
        assert not public_url(url)


def test_excerpt_uses_relevant_visible_text():
    html = "<script>eclipse fake</script><nav>eclipse menu</nav><p>Solar eclipse July 2028</p>"
    excerpt = page_excerpt(html, "When is the solar eclipse?")
    assert "July 2028" in excerpt
    assert "fake" not in excerpt
    assert "menu" not in excerpt


async def test_slow_page_fetch_is_cancelled():
    import asyncio

    from custom_components.assist_search_router.web_evidence import gather_with_budget

    completed = []
    cancelled = []

    async def fast():
        completed.append(True)

    async def slow():
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.append(True)

    await gather_with_budget([fast(), slow()], 0.02)
    assert completed == [True]
    assert cancelled == [True]
