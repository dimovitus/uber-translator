"""Quick Gemini connectivity check (loads .env via config)."""

import asyncio
import sys

from config import get_settings
from domain.entities import AIWordContext
from infrastructure.ai.gemini import GeminiAIProvider


async def main() -> int:
    settings = get_settings()
    if not settings.gemini_api_key:
        print("GEMINI_API_KEY is not set")
        return 1

    provider = GeminiAIProvider(
        settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_sec=settings.ai_timeout_sec,
    )
    context = AIWordContext(
        term="conclusion",
        translation="заключение",
        source_lang="en",
        target_lang="ru",
    )

    try:
        result = await provider.examples(context)
    except Exception as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}")
        return 1

    print(f"OK model={settings.gemini_model} examples={len(result.examples)}")
    if result.examples:
        print(result.examples[0][:120])
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
