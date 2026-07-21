"""Tests for AI examples parser."""

from infrastructure.ai.parsers import parse_examples_response


def test_parse_examples_response_json():
    transcription, examples = parse_examples_response(
        '{"transcription": "кондактинг", "examples": ["One.", "Two.", "Three.", "Four."]}',
        limit=3,
    )

    assert transcription == "кондактинг"
    assert examples == ["One.", "Two.", "Three."]


def test_parse_examples_response_fallback_to_lines():
    transcription, examples = parse_examples_response(
        "Hello world.\nHi there.\nGood morning.",
        limit=3,
    )

    assert transcription is None
    assert examples == ["Hello world.", "Hi there.", "Good morning."]
