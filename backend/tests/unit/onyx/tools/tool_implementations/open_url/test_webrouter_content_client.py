from __future__ import annotations

from typing import Any

import pytest
from web_router import (
    ExtractedDocument,
    ExtractFailure,
    ExtractResponse,
    WebRouterError,
)

import onyx.tools.tool_implementations.open_url.webrouter as webrouter_module
from onyx.tools.tool_implementations.open_url.webrouter import WebRouterContentClient


class FakeWebRouter:
    """Stands in for `web_router.WebRouter`; records each extract call."""

    def __init__(self, outcome: ExtractResponse | WebRouterError) -> None:
        self.outcome = outcome
        self.calls: list[tuple[list[str], dict[str, Any]]] = []

    def __call__(self, *, use_environment: bool) -> FakeWebRouter:
        assert use_environment is False
        return self

    def __enter__(self) -> FakeWebRouter:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        return None

    def extract(self, urls: list[str], **kwargs: Any) -> ExtractResponse:
        self.calls.append((urls, kwargs))
        if isinstance(self.outcome, WebRouterError):
            raise self.outcome
        return self.outcome


def _install(
    monkeypatch: pytest.MonkeyPatch, outcome: ExtractResponse | WebRouterError
) -> FakeWebRouter:
    fake = FakeWebRouter(outcome)
    monkeypatch.setattr(webrouter_module, "WebRouter", fake)
    return fake


def test_contents_maps_pages_and_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _install(
        monkeypatch,
        ExtractResponse(
            provider="tavily",
            documents=[
                ExtractedDocument(
                    url="https://onyx.app/", title="Onyx", content="# Onyx"
                ),
                ExtractedDocument(url="https://empty.example/", content=""),
            ],
            failures=[ExtractFailure(url="https://down.example/", error="HTTP 503")],
        ),
    )
    urls = ["https://onyx.app/", "https://empty.example/", "https://down.example/"]

    results = WebRouterContentClient(timeout_seconds=20).contents(urls)

    assert [(result.link, result.scrape_successful) for result in results] == [
        ("https://onyx.app/", True),
        ("https://empty.example/", False),
        ("https://down.example/", False),
    ]
    assert results[0].title == "Onyx"
    assert results[0].full_content == "# Onyx"
    assert results[2].failure_reason == "HTTP 503"
    assert fake.calls == [
        (urls, {"format": "markdown", "timeout": 20, "data_apis": False})
    ]


def test_contents_marks_every_url_failed_when_nothing_came_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(monkeypatch, WebRouterError("every backend failed"))

    results = WebRouterContentClient().contents(
        ["https://a.example/", "https://b.example/"]
    )

    assert [result.scrape_successful for result in results] == [False, False]
    assert {result.failure_reason for result in results} == {"every backend failed"}


def test_contents_with_no_urls_makes_no_call(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _install(monkeypatch, WebRouterError("unused"))

    assert WebRouterContentClient().contents([]) == []
    assert fake.calls == []
