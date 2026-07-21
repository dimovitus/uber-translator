"""Unit tests for GoogleTranslator."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from infrastructure.translation.errors import TranslationError
from infrastructure.translation.google import GoogleTranslator


def _mock_response(payload, *, status_code: int = 200):
    response = MagicMock()
    response.status_code = status_code
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        import httpx
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error",
            request=MagicMock(),
            response=response,
        )
    else:
        response.json.return_value = payload
    return response


@pytest.mark.asyncio
async def test_google_translator_success():
    client = AsyncMock()
    client.get.return_value = _mock_response(
        [[["привет", "hello", None, None, 10]], None, "en"],
    )
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    with patch("infrastructure.translation.google.httpx.AsyncClient", return_value=client):
        translator = GoogleTranslator()
        result = await translator.translate("hello", "auto", "ru")

    assert result.translation == "привет"
    assert result.provider == "google"
    assert result.source_lang == "en"
    assert result.detected_language == "en"


@pytest.mark.asyncio
async def test_google_translator_empty_text():
    translator = GoogleTranslator()
    with pytest.raises(TranslationError, match="empty"):
        await translator.translate("  ", "en", "ru")


@pytest.mark.asyncio
async def test_google_translator_http_error():
    client = AsyncMock()
    client.get.return_value = _mock_response([], status_code=503)
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    with patch("infrastructure.translation.google.httpx.AsyncClient", return_value=client):
        translator = GoogleTranslator()
        with pytest.raises(TranslationError, match="request failed"):
            await translator.translate("hello", "en", "ru")
