"""Fetch AI examples for a word (translation + usage sentences)."""

from __future__ import annotations

from delivery.presenters.ai import AIPresenter
from di.container import Container
from domain.entities import AIWordContext, User
from domain.errors import AIError


async def fetch_word_examples(
    container: Container,
    user: User,
    *,
    term: str,
    translation: str,
) -> str | None:
    ai_service = await container.ai_engine_for_user(user.id)
    if ai_service is None:
        return None

    settings = await container.settings_service.get(user.id)
    context = AIWordContext(
        term=term.strip(),
        translation=translation.strip(),
        source_lang=settings.learning_language if settings else "en",
        target_lang=settings.native_language if settings else "ru",
    )

    try:
        result = await ai_service.examples(context)
    except AIError:
        return None

    return AIPresenter.examples(result)


async def send_word_examples(
    message,
    container: Container,
    user: User,
    *,
    term: str,
    translation: str,
    show_translation: bool = False,
) -> bool:
    text = await fetch_word_examples(container, user, term=term, translation=translation)
    if not text:
        return False
    if show_translation:
        text = f"📖 «{term}» — {translation}\n\n{text}"
    await message.answer(text)
    return True
