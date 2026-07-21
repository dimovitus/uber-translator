"""Unit tests for Gemini AI provider."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from domain.entities import AIWordContext
from infrastructure.ai.errors import AIProviderNotConfiguredError
from infrastructure.ai.gemini import GeminiAIProvider


def _context() -> AIWordContext:
    return AIWordContext(term="hello", translation="привет", source_lang="en", target_lang="ru")


def _mock_gemini_response(text: str):
    response = MagicMock()
    response.raise_for_status = MagicMock()
    response.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": text}]}}],
    }
    return response


@pytest.mark.asyncio
async def test_examples_parses_json_with_transcription():
    client = AsyncMock()
    client.post.return_value = _mock_gemini_response(
        '{"transcription": "хэлоу", "examples": ["Hello world.", "Hi there.", "Good morning."]}',
    )
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    provider = GeminiAIProvider("test-key")
    with patch("infrastructure.ai.gemini.httpx.AsyncClient", return_value=client):
        result = await provider.examples(_context())

    assert result.transcription == "хэлоу"
    assert len(result.examples) == 3
    assert result.provider == "gemini"


@pytest.mark.asyncio
async def test_examples_parses_lines():
    client = AsyncMock()
    client.post.return_value = _mock_gemini_response("Hello world.\nHi there.\nGood morning.")
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    provider = GeminiAIProvider("test-key")
    with patch("infrastructure.ai.gemini.httpx.AsyncClient", return_value=client):
        result = await provider.examples(_context())

    assert len(result.examples) == 3
    assert result.provider == "gemini"


@pytest.mark.asyncio
async def test_similar_words_parses_json():
    client = AsyncMock()
    client.post.return_value = _mock_gemini_response(
        '{"words": ["hi", "hey", "greeting", "salute", "howdy"]}',
    )
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    provider = GeminiAIProvider("test-key")
    with patch("infrastructure.ai.gemini.httpx.AsyncClient", return_value=client):
        result = await provider.similar_words(_context())

    assert result.words == ["hi", "hey", "greeting", "salute", "howdy"]


@pytest.mark.asyncio
async def test_idioms_parses_json():
    client = AsyncMock()
    client.post.return_value = _mock_gemini_response(
        '{"idioms": [{"idiom": "say hello", "meaning": "to greet someone"}]}',
    )
    client.__aenter__.return_value = client
    client.__aexit__.return_value = None

    provider = GeminiAIProvider("test-key")
    with patch("infrastructure.ai.gemini.httpx.AsyncClient", return_value=client):
        result = await provider.idioms(_context())

    assert len(result.idioms) == 1
    assert result.idioms[0].idiom == "say hello"


def test_missing_api_key_raises():
    with pytest.raises(AIProviderNotConfiguredError):
        GeminiAIProvider(None)
