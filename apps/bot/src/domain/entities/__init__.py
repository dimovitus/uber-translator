"""Domain entities."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from uuid import UUID

from domain.value_objects.ai_provider import AIConnectionProfile


class CardState(StrEnum):
    NEW = "new"
    LEARNING = "learning"
    REVIEW = "review"
    RELEARNING = "relearning"
    LEARNED = "learned"


@dataclass
class User:
    id: UUID
    telegram_id: int
    username: str | None
    first_name: str | None
    locale: str
    created_at: datetime
    last_active_at: datetime


@dataclass
class UserSettings:
    user_id: UUID
    ui_language: str
    native_language: str
    learning_language: str
    daily_new_limit: int
    daily_review_limit: int
    reminders_enabled: bool
    timezone: str
    reminder_time: str  # HH:MM in user's timezone
    ai_provider: str | None = None
    ai_api_key: str | None = None
    ai_base_url: str | None = None
    ai_model: str | None = None
    ai_profiles: dict[str, AIConnectionProfile] = field(default_factory=dict)


@dataclass
class UserStats:
    user_id: UUID
    current_streak: int
    longest_streak: int
    total_xp: int
    cards_learned: int
    last_study_date: datetime | None


@dataclass
class Deck:
    id: UUID
    user_id: UUID
    name: str
    source_lang: str
    target_lang: str
    is_public: bool
    card_count: int
    created_at: datetime


@dataclass
class Card:
    id: UUID
    deck_id: UUID
    term: str
    translation: str
    example_sentence: str | None
    phonetic: str | None
    audio_url: str | None
    created_at: datetime
    tags: list[str] = field(default_factory=list)


@dataclass
class Tag:
    id: UUID
    user_id: UUID
    name: str
    created_at: datetime


@dataclass
class WordEntry:
    id: UUID
    deck_id: UUID
    deck_name: str
    term: str
    translation: str
    tags: list[str]
    example_sentence: str | None
    phonetic: str | None
    audio_url: str | None
    created_at: datetime


@dataclass
class ReviewSchedule:
    word_id: UUID
    due_at: datetime
    interval_days: int
    repetitions: int
    state: CardState
    lapses: int


@dataclass
class CardProgress:
    id: UUID
    user_id: UUID
    card_id: UUID
    state: CardState
    stability: float
    difficulty: float
    interval_days: int
    repetitions: int
    lapses: int
    due_at: datetime
    last_reviewed_at: datetime | None
    correct_answers: int = 0
    learned_at: datetime | None = None


@dataclass
class ReviewLog:
    id: UUID
    user_id: UUID
    card_id: UUID
    session_id: UUID | None
    grade: int
    response_time_ms: int
    stability_before: float
    stability_after: float
    reviewed_at: datetime


@dataclass
class StudySession:
    id: UUID
    user_id: UUID
    deck_id: UUID
    cards_reviewed: int
    cards_new: int
    duration_sec: int
    started_at: datetime
    finished_at: datetime | None = None


@dataclass
class TranslationResult:
    term: str
    translation: str
    source_lang: str
    target_lang: str
    provider: str
    detected_language: str | None = None


@dataclass
class QuizTask:
    id: UUID
    word_id: UUID
    type: str
    prompt: str
    correct_answer: str
    options: list[str] = field(default_factory=list)
    audio_url: str | None = None
    context: str | None = None
    hint: str | None = None


@dataclass
class QuizSession:
    id: UUID
    tasks: list[QuizTask]
    word_count: int
    types: list[str]


@dataclass
class QuizResult:
    task_id: UUID
    word_id: UUID
    is_correct: bool
    correct_answer: str
    user_answer: str


@dataclass
class ReminderNotification:
    id: UUID
    user_id: UUID
    type: str
    title: str
    message: str
    due_cards_count: int
    timezone: str
    local_date: str
    scheduled_at: datetime


@dataclass
class DailyCheckResult:
    checked_users: int
    sent_notifications: int
    skipped_users: int
    notifications: list[ReminderNotification]


@dataclass(frozen=True)
class AIWordContext:
    term: str
    translation: str
    source_lang: str = "en"
    target_lang: str = "ru"


@dataclass
class AIExamplesResult:
    examples: list[str]
    provider: str
    transcription: str | None = None


@dataclass
class AIExplanationResult:
    text: str
    provider: str


@dataclass
class AIMnemonicResult:
    text: str
    provider: str


@dataclass
class AISimilarWordsResult:
    words: list[str]
    provider: str


@dataclass
class AIIdiomItem:
    idiom: str
    meaning: str


@dataclass
class AIIdiomsResult:
    idioms: list[AIIdiomItem]
    provider: str
