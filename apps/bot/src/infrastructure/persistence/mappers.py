"""ORM model ↔ domain entity mappers."""

from uuid import UUID

from domain.entities import (
    Card,
    CardProgress,
    CardState,
    Deck,
    ReviewLog,
    StudySession,
    Tag,
    User,
    UserSettings,
    UserStats,
)
from domain.services.ai_profiles import parse_ai_profiles, serialize_ai_profiles
from infrastructure.persistence.schema.models import (
    CardModel,
    CardProgressModel,
    DeckModel,
    ReviewLogModel,
    StudySessionModel,
    TagModel,
    UserModel,
    UserSettingsModel,
    UserStatsModel,
)


def to_user(model: UserModel) -> User:
    return User(
        id=UUID(model.id),
        telegram_id=model.telegram_id,
        username=model.username,
        first_name=model.first_name,
        locale=model.locale,
        created_at=model.created_at,
        last_active_at=model.last_active_at,
    )


def to_user_settings(model: UserSettingsModel) -> UserSettings:
    return UserSettings(
        user_id=UUID(model.user_id),
        ui_language=model.ui_language,
        native_language=model.native_language,
        learning_language=model.learning_language,
        daily_new_limit=model.daily_new_limit,
        daily_review_limit=model.daily_review_limit,
        reminders_enabled=model.reminders_enabled,
        timezone=model.timezone,
        reminder_time=model.reminder_time,
        ai_provider=model.ai_provider,
        ai_api_key=model.ai_api_key,
        ai_base_url=model.ai_base_url,
        ai_model=model.ai_model,
        ai_profiles=parse_ai_profiles(getattr(model, "ai_profiles", None) or "{}"),
    )


def to_user_stats(model: UserStatsModel) -> UserStats:
    return UserStats(
        user_id=UUID(model.user_id),
        current_streak=model.current_streak,
        longest_streak=model.longest_streak,
        total_xp=model.total_xp,
        cards_learned=model.cards_learned,
        last_study_date=model.last_study_date,
    )


def to_deck(model: DeckModel) -> Deck:
    return Deck(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        name=model.name,
        source_lang=model.source_lang,
        target_lang=model.target_lang,
        is_public=model.is_public,
        card_count=model.card_count,
        created_at=model.created_at,
    )


def to_card(model: CardModel, *, tags: list[str] | None = None) -> Card:
    return Card(
        id=UUID(model.id),
        deck_id=UUID(model.deck_id),
        term=model.term,
        translation=model.translation,
        example_sentence=model.example_sentence,
        phonetic=model.phonetic,
        audio_url=model.audio_url,
        created_at=model.created_at,
        tags=tags or [],
    )


def to_tag(model: TagModel) -> Tag:
    return Tag(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        name=model.name,
        created_at=model.created_at,
    )


def to_card_progress(model: CardProgressModel) -> CardProgress:
    return CardProgress(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        card_id=UUID(model.card_id),
        state=CardState(model.state),
        stability=model.stability,
        difficulty=model.difficulty,
        interval_days=model.interval_days,
        repetitions=model.repetitions,
        lapses=model.lapses,
        due_at=model.due_at,
        last_reviewed_at=model.last_reviewed_at,
        correct_answers=model.correct_answers,
        learned_at=model.learned_at,
    )


def to_review_log(model: ReviewLogModel) -> ReviewLog:
    return ReviewLog(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        card_id=UUID(model.card_id),
        session_id=UUID(model.session_id) if model.session_id else None,
        grade=model.grade,
        response_time_ms=model.response_time_ms,
        stability_before=model.stability_before,
        stability_after=model.stability_after,
        reviewed_at=model.reviewed_at,
    )


def to_study_session(model: StudySessionModel) -> StudySession:
    return StudySession(
        id=UUID(model.id),
        user_id=UUID(model.user_id),
        deck_id=UUID(model.deck_id),
        cards_reviewed=model.cards_reviewed,
        cards_new=model.cards_new,
        duration_sec=model.duration_sec,
        started_at=model.started_at,
        finished_at=model.finished_at,
    )


def apply_user_settings(model: UserSettingsModel, entity: UserSettings) -> None:
    model.ui_language = entity.ui_language
    model.native_language = entity.native_language
    model.learning_language = entity.learning_language
    model.daily_new_limit = entity.daily_new_limit
    model.daily_review_limit = entity.daily_review_limit
    model.reminders_enabled = entity.reminders_enabled
    model.timezone = entity.timezone
    model.reminder_time = entity.reminder_time
    model.ai_provider = entity.ai_provider
    model.ai_api_key = entity.ai_api_key
    model.ai_base_url = entity.ai_base_url
    model.ai_model = entity.ai_model
    model.ai_profiles = serialize_ai_profiles(entity.ai_profiles)


def apply_user_stats(model: UserStatsModel, entity: UserStats) -> None:
    model.current_streak = entity.current_streak
    model.longest_streak = entity.longest_streak
    model.total_xp = entity.total_xp
    model.cards_learned = entity.cards_learned
    model.last_study_date = entity.last_study_date


def apply_card_progress(model: CardProgressModel, entity: CardProgress) -> None:
    model.state = entity.state.value
    model.stability = entity.stability
    model.difficulty = entity.difficulty
    model.interval_days = entity.interval_days
    model.repetitions = entity.repetitions
    model.lapses = entity.lapses
    model.due_at = entity.due_at
    model.last_reviewed_at = entity.last_reviewed_at
    model.correct_answers = entity.correct_answers
    model.learned_at = entity.learned_at
