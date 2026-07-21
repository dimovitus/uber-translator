"""DI container wiring."""

from uuid import UUID

from application import (
    AIEngineService,
    DashboardService,
    DeckService,
    DictionaryService,
    GamificationService,
    LearningProgressService,
    NotificationEngineService,
    QuizEngineService,
    ReviewEngineService,
    StudyService,
    UserService,
)
from application.ai.resolver import get_ai_engine_for_user
from application.game.service import GameModeService
from application.settings.service import SettingsService
from application.translation.service import TranslationService
from config import Settings
from domain.ports.notification import INotificationSender
from domain.services.card_selector import CardSelector
from domain.services.notification_engine import NotificationEngine
from domain.services.quiz_engine import QuizEngine
from domain.services.review_engine import ReviewEngine
from infrastructure.cache import create_cache
from infrastructure.notification.sender import LoggingNotificationSender
from infrastructure.persistence.database import Database
from infrastructure.persistence.repositories import (
    CardProgressRepository,
    CardRepository,
    DashboardRepository,
    DeckRepository,
    NotificationLogRepository,
    ReviewLogRepository,
    StudySessionRepository,
    TagRepository,
    UserRepository,
    UserSettingsRepository,
    UserStatsRepository,
)
from infrastructure.queue import create_job_queue
from infrastructure.translation import create_translator


class Container:
    """Wires infrastructure adapters to application services."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.database = Database(settings.database_url, echo=settings.database_echo)

        session_factory = self.database.session_factory

        # Repositories
        self.user_repo = UserRepository(session_factory)
        self.settings_repo = UserSettingsRepository(session_factory)
        self.stats_repo = UserStatsRepository(session_factory)
        self.deck_repo = DeckRepository(session_factory)
        self.card_repo = CardRepository(session_factory)
        self.tag_repo = TagRepository(session_factory)
        self.progress_repo = CardProgressRepository(session_factory)
        self.review_log_repo = ReviewLogRepository(session_factory)
        self.session_repo = StudySessionRepository(session_factory)
        self.notification_log_repo = NotificationLogRepository(session_factory)
        self.dashboard_repo = DashboardRepository(session_factory)

        # Infrastructure
        self.cache = create_cache(settings.redis_url)
        self.job_queue = create_job_queue(settings.redis_url)

        # Translation
        self.translator = create_translator(settings)
        self.translation_service = TranslationService(
            self.translator,
            cache=self.cache,
            cache_ttl_sec=settings.translator_cache_ttl_sec,
        )

        # Domain helpers
        self.card_selector = CardSelector()
        self.review_engine = ReviewEngine()
        self.quiz_engine = QuizEngine()
        self.notification_engine = NotificationEngine(
            window_minutes=settings.notification_reminder_window_minutes,
        )

        # Application services
        self.user_service = UserService(self.user_repo, self.settings_repo, self.stats_repo)
        self.settings_service = SettingsService(self.settings_repo)
        self.deck_service = DeckService(self.deck_repo, self.settings_repo)
        self.dictionary_service = DictionaryService(
            self.card_repo,
            self.deck_repo,
            self.tag_repo,
            self.progress_repo,
            self.settings_repo,
            self.deck_service,
            self.translation_service,
        )
        self.review_engine_service = ReviewEngineService(
            self.progress_repo,
            self.card_repo,
            self.review_engine,
        )
        self.gamification_service = GamificationService(self.stats_repo, self.settings_repo)
        self.learning_progress_service = LearningProgressService(
            self.progress_repo,
            self.gamification_service,
        )
        self.study_service = StudyService(
            self.progress_repo,
            self.session_repo,
            self.card_repo,
            self.settings_repo,
            self.deck_service,
            self.review_engine_service,
            self.gamification_service,
            self.learning_progress_service,
            card_selector=self.card_selector,
        )
        self.quiz_engine_service = QuizEngineService(self.quiz_engine)
        self.game_mode_service = GameModeService()
        self.dashboard_service = DashboardService(
            self.dashboard_repo,
            self.stats_repo,
            self.progress_repo,
            self.settings_repo,
        )
        self.notification_engine_service = self.build_notification_service(LoggingNotificationSender())

    async def ai_engine_for_user(self, user_id: UUID) -> AIEngineService | None:
        return await get_ai_engine_for_user(
            user_id,
            settings_repo=self.settings_repo,
            app_settings=self.settings,
        )

    def build_notification_service(
        self,
        sender: INotificationSender,
    ) -> NotificationEngineService:
        return NotificationEngineService(
            self.settings_repo,
            self.progress_repo,
            self.notification_log_repo,
            sender=sender,
            engine=self.notification_engine,
        )

    async def shutdown(self) -> None:
        close = getattr(self.cache, "close", None)
        if close is not None:
            await close()
        close = getattr(self.job_queue, "close", None)
        if close is not None:
            await close()
        await self.database.dispose()


def create_container(settings: Settings | None = None) -> Container:
    return Container(settings or Settings())
