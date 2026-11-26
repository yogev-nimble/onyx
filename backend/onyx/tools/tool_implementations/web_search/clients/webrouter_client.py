from __future__ import annotations

from datetime import datetime

from web_router import SearchResult, WebRouter, WebRouterError

from onyx.connectors.cross_connector_utils.miscellaneous_utils import time_str_to_utc
from onyx.error_handling.error_codes import OnyxErrorCode
from onyx.error_handling.exceptions import OnyxError
from onyx.tools.tool_implementations.web_search.models import (
    WebSearchProvider,
    WebSearchResult,
)
from onyx.tools.tool_implementations.web_search.utils import extract_site_operators
from onyx.utils.logger import setup_logger

logger = setup_logger()

WEBROUTER_MAX_RESULTS = 20
_DEFAULT_TIMEOUT_SECONDS = 30


class WebRouterSearchClient(WebSearchProvider):
    """Web search through the open-source WebRouter library.

    WebRouter sends each query to one search backend. If that backend fails,
    the next backend answers. It needs no API key: with no backend key it uses
    the keyless tiers of its backends. A backend key in the API server
    environment, for example `TAVILY_API_KEY` or `EXA_API_KEY`, puts that
    backend first.
    """

    def __init__(
        self,
        *,
        num_results: int = 10,
        timeout_seconds: int = _DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("WebRouter provider config 'timeout_seconds' must be > 0.")
        self._num_results = max(1, min(num_results, WEBROUTER_MAX_RESULTS))
        self._timeout_seconds = timeout_seconds

    @property
    def supports_site_filter(self) -> bool:
        # Not every backend reads `site:`; it is sent as a domain filter instead.
        return False

    def search(self, query: str) -> list[WebSearchResult]:
        site_operators = extract_site_operators(query)
        try:
            with WebRouter() as router:
                response = router.search(
                    site_operators.query or query,
                    max_results=self._num_results,
                    include_domains=site_operators.include_domains or None,
                    exclude_domains=site_operators.exclude_domains or None,
                    timeout=self._timeout_seconds,
                    data_apis=False,
                )
        except WebRouterError as exc:
            raise ValueError(f"WebRouter search failed: {exc}") from exc

        logger.debug("WebRouter search served by %s.", response.provider)
        return [
            _to_web_search_result(result) for result in response.results if result.url
        ]

    def test_connection(self) -> dict[str, str]:
        try:
            results = self.search("test")
        except ValueError as exc:
            raise OnyxError(OnyxErrorCode.BAD_REQUEST, str(exc)) from exc
        if not results:
            raise OnyxError(
                OnyxErrorCode.BAD_REQUEST,
                "WebRouter search returned no results.",
            )
        logger.info("Web search provider test succeeded for WebRouter.")
        return {"status": "ok"}


def _to_web_search_result(result: SearchResult) -> WebSearchResult:
    return WebSearchResult(
        title=result.title.strip(),
        link=result.url,
        snippet=(result.description or result.content).strip(),
        published_date=parse_webrouter_published_date(result.published_date),
    )


def parse_webrouter_published_date(value: str | None) -> datetime | None:
    """WebRouter dates are strings in the backend's format; None if unreadable."""
    if not value:
        return None
    try:
        return time_str_to_utc(value)
    except ValueError:
        return None
