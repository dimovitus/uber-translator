"""SQLAlchemy ORM models."""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Table,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from infrastructure.persistence.schema.base import Base


card_tags = Table(
    "card_tags",
    Base.metadata,
    Column("card_id", String(36), ForeignKey("cards.id", ondelete="CASCADE"), primary_key=True),
    Column("tag_id", String(36), ForeignKey("tags.id", ondelete="CASCADE"), primary_key=True),
)


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    telegram_id: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False, index=True)
    username: Mapped[str | None] = mapped_column(String(255))
    first_name: Mapped[str | None] = mapped_column(String(255))
    locale: Mapped[str] = mapped_column(String(10), nullable=False, default="ru")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_active_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    settings: Mapped["UserSettingsModel | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    stats: Mapped["UserStatsModel | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    decks: Mapped[list["DeckModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    card_progress: Mapped[list["CardProgressModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    review_logs: Mapped[list["ReviewLogModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    study_sessions: Mapped[list["StudySessionModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    tags: Mapped[list["TagModel"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class UserSettingsModel(Base):
    __tablename__ = "user_settings"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    ui_language: Mapped[str] = mapped_column(String(10), nullable=False, default="ru")
    native_language: Mapped[str] = mapped_column(String(10), nullable=False, default="ru")
    learning_language: Mapped[str] = mapped_column(String(10), nullable=False, default="en")
    daily_new_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=20)
    daily_review_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    reminders_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    reminder_time: Mapped[str] = mapped_column(String(5), nullable=False, default="09:00")
    ai_provider: Mapped[str | None] = mapped_column(String(32))
    ai_api_key: Mapped[str | None] = mapped_column(Text())
    ai_base_url: Mapped[str | None] = mapped_column(String(512))
    ai_model: Mapped[str | None] = mapped_column(String(128))
    ai_profiles: Mapped[str] = mapped_column(Text(), nullable=False, default="{}")

    user: Mapped["UserModel"] = relationship(back_populates="settings")


class NotificationLogModel(Base):
    __tablename__ = "notification_logs"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "notification_type",
            "local_date",
            name="uq_notification_logs_user_type_date",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notification_type: Mapped[str] = mapped_column(String(32), nullable=False)
    local_date: Mapped[str] = mapped_column(String(10), nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class UserStatsModel(Base):
    __tablename__ = "user_stats"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    longest_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_xp: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cards_learned: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_study_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["UserModel"] = relationship(back_populates="stats")


class DeckModel(Base):
    __tablename__ = "decks"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_decks_user_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_lang: Mapped[str] = mapped_column(String(10), nullable=False)
    target_lang: Mapped[str] = mapped_column(String(10), nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    card_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["UserModel"] = relationship(back_populates="decks")
    cards: Mapped[list["CardModel"]] = relationship(
        back_populates="deck",
        cascade="all, delete-orphan",
    )
    study_sessions: Mapped[list["StudySessionModel"]] = relationship(
        back_populates="deck",
        cascade="all, delete-orphan",
    )


class CardModel(Base):
    __tablename__ = "cards"
    __table_args__ = (
        UniqueConstraint("deck_id", "term_normalized", name="uq_cards_deck_term_normalized"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    deck_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("decks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    term: Mapped[str] = mapped_column(Text, nullable=False)
    term_normalized: Mapped[str] = mapped_column(Text, nullable=False)
    translation: Mapped[str] = mapped_column(Text, nullable=False)
    example_sentence: Mapped[str | None] = mapped_column(Text)
    phonetic: Mapped[str | None] = mapped_column(String(255))
    audio_url: Mapped[str | None] = mapped_column(String(512))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    deck: Mapped["DeckModel"] = relationship(back_populates="cards")
    tags: Mapped[list["TagModel"]] = relationship(
        secondary=card_tags,
        back_populates="cards",
    )
    progress: Mapped[list["CardProgressModel"]] = relationship(
        back_populates="card",
        cascade="all, delete-orphan",
    )
    review_logs: Mapped[list["ReviewLogModel"]] = relationship(
        back_populates="card",
        cascade="all, delete-orphan",
    )


class CardProgressModel(Base):
    __tablename__ = "card_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "card_id", name="uq_card_progress_user_card"),
        Index("ix_card_progress_user_due", "user_id", "due_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    card_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("cards.id", ondelete="CASCADE"),
        nullable=False,
    )
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="new")
    stability: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    difficulty: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    interval_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    repetitions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lapses: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    learned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["UserModel"] = relationship(back_populates="card_progress")
    card: Mapped["CardModel"] = relationship(back_populates="progress")


class StudySessionModel(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (Index("ix_study_sessions_user_started_at", "user_id", "started_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    deck_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("decks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    cards_reviewed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cards_new: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    user: Mapped["UserModel"] = relationship(back_populates="study_sessions")
    deck: Mapped["DeckModel"] = relationship(back_populates="study_sessions")
    review_logs: Mapped[list["ReviewLogModel"]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
    )


class ReviewLogModel(Base):
    __tablename__ = "review_logs"
    __table_args__ = (Index("ix_review_logs_user_reviewed_at", "user_id", "reviewed_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    card_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("cards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    session_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("study_sessions.id", ondelete="SET NULL"),
        index=True,
    )
    grade: Mapped[int] = mapped_column(Integer, nullable=False)
    response_time_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    stability_before: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stability_after: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    reviewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["UserModel"] = relationship(back_populates="review_logs")
    card: Mapped["CardModel"] = relationship(back_populates="review_logs")
    session: Mapped["StudySessionModel | None"] = relationship(back_populates="review_logs")


class TagModel(Base):
    __tablename__ = "tags"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_tags_user_name"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["UserModel"] = relationship(back_populates="tags")
    cards: Mapped[list["CardModel"]] = relationship(
        secondary=card_tags,
        back_populates="tags",
    )
