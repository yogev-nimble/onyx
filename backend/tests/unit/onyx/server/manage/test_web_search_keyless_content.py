from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from onyx.error_handling.exceptions import OnyxError
from onyx.server.manage.web_search import api
from onyx.server.manage.web_search.models import WebContentProviderTestRequest
from onyx.tools.tool_implementations.open_url.models import WebContent
from onyx.tools.tool_implementations.web_search.models import WebContentProviderConfig
from shared_configs.enums import WebContentProviderType


def _request(provider_type: WebContentProviderType) -> WebContentProviderTestRequest:
    return WebContentProviderTestRequest(
        provider_type=provider_type,
        use_stored_key=True,
        config=WebContentProviderConfig(),
    )


def test_content_test_endpoint_runs_keyless_provider_without_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fetch_stored = MagicMock()
    monkeypatch.setattr(api, "fetch_web_content_provider_by_type", fetch_stored)
    provider = MagicMock()
    provider.contents.return_value = [
        WebContent(title="Example", link="https://example.com", full_content="Body")
    ]
    build = MagicMock(return_value=provider)
    monkeypatch.setattr(api, "build_content_provider_from_config", build)

    result = api.test_content_provider(
        _request(WebContentProviderType.WEBROUTER), MagicMock(), MagicMock()
    )

    assert result == {"status": "ok"}
    assert build.call_args.kwargs["api_key"] == ""
    fetch_stored.assert_not_called()


def test_content_test_endpoint_still_requires_key_for_keyed_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api, "fetch_web_content_provider_by_type", lambda *_: None)
    build = MagicMock()
    monkeypatch.setattr(api, "build_content_provider_from_config", build)

    with pytest.raises(OnyxError):
        api.test_content_provider(
            _request(WebContentProviderType.TAVILY), MagicMock(), MagicMock()
        )

    build.assert_not_called()
