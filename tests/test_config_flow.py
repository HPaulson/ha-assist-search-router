"""Tests for search endpoint validation."""

import pytest

from custom_components.assist_search_router.config_flow import valid_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("", True),
        ("http://localhost:8080", True),
        ("https://search.example.org", True),
        ("https://search example.org", False),
        ("https://user:password@search.example.org", False),
        ("https://search.example.org?format=json", False),
        ("https://search.example.org:99999", False),
        ("file:///tmp/search", False),
    ],
)
def test_search_url(url, expected):
    """Accept only HTTP endpoints without credentials or query parameters."""
    assert valid_url(url) is expected
