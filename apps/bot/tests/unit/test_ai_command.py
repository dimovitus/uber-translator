"""Unit tests for AI command parsing and errors."""

import pytest

from delivery.handlers.commands.ai import normalize_ai_term
from domain.errors import AIError, AIRequestError
from infrastructure.ai.errors import AIRequestError as InfraAIRequestError


def test_normalize_ai_term_strips_angle_brackets():
    assert normalize_ai_term("<Conclusion>") == "Conclusion"
    assert normalize_ai_term("< hello >") == "hello"
    assert normalize_ai_term("hello") == "hello"


def test_ai_request_error_is_domain_ai_error():
    error = InfraAIRequestError("Gemini AI request failed")
    assert isinstance(error, AIError)
    assert isinstance(error, AIRequestError)
