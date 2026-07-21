"""Pytest fixtures for infrastructure tests."""

import pytest

from application.deck.service import DeckService
from application.dictionary.service import DictionaryService
from application.user.service import UserService
from domain.entities import TranslationResult
from infrastructure.persistence.database import Database
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
    DeckRepository,
    TagRepository,
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)
from infrastructure.persistence.schema import Base


class FakeTranslationService:
    async def translate_with_cache(self, text: str, source_lang: str, target_lang: str) -> TranslationResult:
        detected = "en" if text.isascii() else "ru"
        if target_lang == "ru" and detected == "en":
            translation = f"[ru]{text}"
        elif target_lang == "en" and detected == "ru":
            if "привет" in text.lower():
                translation = "greeting"
            elif "поглощ" in text.lower():
                translation = "absorb"
            else:
                translation = "word"
        else:
            translation = f"[{target_lang}]{text}"
        return TranslationResult(
            term=text,
            translation=translation,
            source_lang=source_lang if source_lang != "auto" else detected,
            target_lang=target_lang,
            provider="fake",
            detected_language=detected if source_lang == "auto" else None,
        )


@pytest.fixture
async def database():
    db = Database("sqlite+aiosqlite:///:memory:")
    async with db.engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield db
    await db.dispose()


@pytest.fixture
def session_factory(database):
    return database.session_factory


@pytest.fixture
def user_service(session_factory):
    return UserService(
        UserRepository(session_factory),
        UserSettingsRepository(session_factory),
        UserStatsRepository(session_factory),
    )


@pytest.fixture
async def dictionary_service(session_factory, user_service):
    deck_service = DeckService(DeckRepository(session_factory), UserSettingsRepository(session_factory))
    service = DictionaryService(
        CardRepository(session_factory),
        DeckRepository(session_factory),
        TagRepository(session_factory),
        CardProgressRepository(session_factory),
        UserSettingsRepository(session_factory),
        deck_service,
        FakeTranslationService(),  # type: ignore[arg-type]
    )
    user, _ = await user_service.get_or_create(555, "dict_user", "Dict")
    return service, user
