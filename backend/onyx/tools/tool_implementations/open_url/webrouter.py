from __future__ import annotations

from collections.abc import Sequence

from web_router import ExtractedDocument, WebRouter, WebRouterError

from onyx.tools.tool_implementations.open_url.models import (
    WebContent,
    WebContentProvider,
)
from onyx.tools.tool_implementations.web_search.clients.webrouter_client import (
    parse_webrouter_published_date,
)
from onyx.utils.logger import setup_logger

logger = setup_logger()

_DEFAULT_TIMEOUT_SECONDS = 55
_MAX_FAILURE_REASON_CHARS = 200


class WebRouterContentClient(WebContentProvider):
    """Page contents through the open-source WebRouter library.

    WebRouter sends the URLs to one extraction backend, which fetches the pages
    on its own servers, so Onyx never connects to the pages. If that backend
    fails, the next backend answers. It needs no API key, and backend keys in
    the API server environment are used first, as for `WebRouterSearchClient`.
    """

    def __init__(self, *, timeout_seconds: int = _DEFAULT_TIMEOUT_SECONDS) -> None:
        self._timeout_seconds = timeout_seconds

    def contents(self, urls: Sequence[str]) -> list[WebContent]:
        if not urls:
            return []
        try:
            with WebRouter() as router:
                response = router.extract(
                    list(urls),
                    format="markdown",
                    timeout=self._timeout_seconds,
                    data_apis=False,
                )
        except WebRouterError as exc:
            # Raised only when no URL came back; partial failures are listed below.
            logger.warning("WebRouter extract failed: %s", exc)
            return [_failed_content(url, str(exc)) for url in urls]

        results = [_to_web_content(document) for document in response.documents]
        for failure in response.failures:
            logger.warning(
                "WebRouter extract failed for url=%s: %s", failure.url, failure.error
            )
            results.append(_failed_content(failure.url, failure.error))
        return results


def _to_web_content(document: ExtractedDocument) -> WebContent:
    return WebContent(
        title=document.title,
        link=document.url,
        full_content=document.content,
        published_date=parse_webrouter_published_date(document.published_date),
        scrape_successful=bool(document.content),
    )


def _failed_content(url: str, reason: str) -> WebContent:
    return WebContent(
        title="",
        link=url,
        full_content="",
        scrape_successful=False,
        failure_reason=reason[:_MAX_FAILURE_REASON_CHARS],
    )
