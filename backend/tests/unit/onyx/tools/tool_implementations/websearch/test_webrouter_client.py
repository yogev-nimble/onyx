from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from web_router import SearchResponse, SearchResult, WebRouterError

import onyx.tools.tool_implementations.web_search.clients.webrouter_client as webrouter_module
from onyx.error_handling.exceptions import OnyxError
from onyx.tools.tool_implementations.web_search.clients.webrouter_client import (
    WEBROUTER_MAX_RESULTS,
    WebRouterSearchClient,
)


class FakeWebRouter:
    """Stands in for `web_router.WebRouter`; records each search call."""

    def __init__(self, outcome: SearchResponse | WebRouterError) -> None:
        self.outcome = outcome
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.closed = False

    def __call__(self, *, use_environment: bool) -> FakeWebRouter:
        assert use_environment is False
        return self

    def __enter__(self) -> FakeWebRouter:
        return self

    def __exit__(self, *_exc_info: object) -> None:
        self.closed = True

    def search(self, query: str, **kwargs: Any) -> SearchResponse:
        self.calls.append((query, kwargs))
        if isinstance(self.outcome, WebRouterError):
            raise self.outcome
        return self.outcome


def _install(
    monkeypatch: pytest.MonkeyPatch, outcome: SearchResponse | WebRouterError
) -> FakeWebRouter:
    fake = FakeWebRouter(outcome)
    monkeypatch.setattr(webrouter_module, "WebRouter", fake)
    return fake


def _response(*results: SearchResult) -> SearchResponse:
    return SearchResponse(provider="nimble", query="q", results=list(results))


def test_search_maps_results(monkeypatch: pytest.MonkeyPatch) -> None:
    fake = _install(
        monkeypatch,
        _response(
            SearchResult(
                url="https://onyx.app/",
                title=" Onyx ",
                description="Open-source AI platform",
                published_date="2026-11-20T10:00:00Z",
            ),
            SearchResult(
                url="https://docs.onyx.app/", content="Docs body", published_date="?"
            ),
            SearchResult(url="", title="No URL"),
        ),
    )

    results = WebRouterSearchClient(num_results=5).search("onyx")

    assert [result.link for result in results] == [
        "https://onyx.app/",
        "https://docs.onyx.app/",
    ]
    assert results[0].title == "Onyx"
    assert results[0].snippet == "Open-source AI platform"
    assert results[0].published_date == datetime(
        2026, 11, 20, 10, 0, tzinfo=timezone.utc
    )
    assert results[1].snippet == "Docs body"
    assert results[1].published_date is None
    assert fake.calls == [
        (
            "onyx",
            {
                "max_results": 5,
                "include_domains": None,
                "exclude_domains": None,
                "timeout": 30,
                "data_apis": False,
            },
        )
    ]
    assert fake.closed


def test_search_sends_site_operators_as_domain_filters(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = _install(monkeypatch, _response())
    client = WebRouterSearchClient()

    client.search("release notes site:github.com -site:reddit.com")

    assert client.supports_site_filter is False
    query, kwargs = fake.calls[0]
    assert query == "release notes"
    assert kwargs["include_domains"] == ["github.com"]
    assert kwargs["exclude_domains"] == ["reddit.com"]


def test_search_raises_value_error_when_every_backend_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(monkeypatch, WebRouterError("all backends failed"))

    with pytest.raises(ValueError, match="all backends failed"):
        WebRouterSearchClient().search("onyx")


def test_num_results_and_timeout_bounds() -> None:
    assert WebRouterSearchClient(num_results=99)._num_results == WEBROUTER_MAX_RESULTS  # noqa: SLF001
    assert WebRouterSearchClient(num_results=0)._num_results == 1  # noqa: SLF001
    with pytest.raises(ValueError, match="timeout_seconds"):
        WebRouterSearchClient(timeout_seconds=0)


def test_test_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(
        monkeypatch, _response(SearchResult(url="https://onyx.app/", title="Onyx"))
    )
    assert WebRouterSearchClient().test_connection() == {"status": "ok"}

    _install(monkeypatch, _response())
    with pytest.raises(OnyxError, match="no results"):
        WebRouterSearchClient().test_connection()

    _install(monkeypatch, WebRouterError("rate limited"))
    with pytest.raises(OnyxError, match="rate limited"):
        WebRouterSearchClient().test_connection()
