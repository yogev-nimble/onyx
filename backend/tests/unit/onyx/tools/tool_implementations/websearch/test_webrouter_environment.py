from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx
import pytest

from onyx.tools.tool_implementations.open_url.webrouter import WebRouterContentClient
from onyx.tools.tool_implementations.web_search.clients.webrouter_client import (
    WebRouterSearchClient,
)


@pytest.mark.parametrize("operation", ["search", "extract"])
def test_real_webrouter_ignores_server_keys(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, operation: str
) -> None:
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("NIMBLE_API_KEY", "TAVILY_API_KEY", "EXA_API_KEY"):
        monkeypatch.setenv(name, "server-only-key")
    requests: list[httpx.Request] = []

    def send(
        _client: httpx.Client, request: httpx.Request, **_kwargs: Any
    ) -> httpx.Response:
        requests.append(request)
        payload = (
            {
                "results": [
                    {
                        "url": "https://example.com/",
                        "title": "Example",
                        "description": "Example page",
                    }
                ]
            }
            if operation == "search"
            else {
                "url": "https://example.com/",
                "status": "success",
                "data": {"markdown": "Example page"},
            }
        )
        return httpx.Response(200, json=payload, request=request)

    monkeypatch.setattr(httpx.Client, "send", send)

    if operation == "search":
        results = WebRouterSearchClient().search("example")
        assert results[0].link == "https://example.com/"
    else:
        contents = WebRouterContentClient().contents(["https://example.com/"])
        assert contents[0].full_content == "Example page"
        assert contents[0].scrape_successful

    assert len(requests) == 1
    assert requests[0].url.host == "sdk.nimbleway.com"
    assert "authorization" not in requests[0].headers
    assert "server-only-key" not in str(requests[0].headers)
    assert b"server-only-key" not in requests[0].content
