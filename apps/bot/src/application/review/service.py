"""Review engine application service."""

from uuid import UUID

from domain.entities import CardProgress, ReviewSchedule
from domain.errors import ProgressNotFoundError, WordNotFoundError
from domain.factories import ReviewLogFactory
from domain.ports import ICardProgressRepository, ICardRepository
from domain.services.review_engine import ReviewEngine


class ReviewEngineService:
    """Receives a word review, persists progress, returns next review date."""

    def __init__(
        self,
        progress_repo: ICardProgressRepository,
        card_repo: ICardRepository,
        engine: ReviewEngine | None = None,
    ) -> None:
        self._progress_repo = progress_repo
        self._card_repo = card_repo
        self._engine = engine or ReviewEngine()

    async def review_word(
        self,
        user_id: UUID,
        word_id: UUID,
        grade: int,
        *,
        session_id: UUID | None = None,
        response_time_ms: int = 0,
    ) -> ReviewSchedule:
        """Review a word and return the next scheduled review date."""
        word = await self._card_repo.find_by_id_for_user(user_id, word_id)
        if word is None:
            raise WordNotFoundError(f"Word not found: {word_id}")

        progress = await self._progress_repo.find_by_user_and_card(user_id, word_id)
        if progress is None:
            raise ProgressNotFoundError(f"Progress not found for word: {word_id}")

        stability_before = progress.stability
        schedule = self._engine.schedule(progress, grade)
        updated = self._engine.apply(progress, grade)
        await self._progress_repo.save_review(
            updated,
            ReviewLogFactory.create(
                user_id,
                word_id,
                grade,
                response_time_ms,
                session_id=session_id,
                stability_before=stability_before,
                stability_after=updated.stability,
            ),
        )

        return schedule

    async def preview_review(
        self,
        user_id: UUID,
        word_id: UUID,
        grade: int,
    ) -> ReviewSchedule:
        """Compute next review date without persisting."""
        progress = await self._get_progress(user_id, word_id)
        return self._engine.schedule(progress, grade)

    async def get_schedule(self, user_id: UUID, word_id: UUID) -> ReviewSchedule:
        """Return current review schedule for a word."""
        progress = await self._get_progress(user_id, word_id)
        return ReviewSchedule(
            word_id=progress.card_id,
            due_at=progress.due_at,
            interval_days=progress.interval_days,
            repetitions=progress.repetitions,
            state=progress.state,
            lapses=progress.lapses,
        )

    async def _get_progress(self, user_id: UUID, word_id: UUID) -> CardProgress:
        word = await self._card_repo.find_by_id_for_user(user_id, word_id)
        if word is None:
            raise WordNotFoundError(f"Word not found: {word_id}")

        progress = await self._progress_repo.find_by_user_and_card(user_id, word_id)
        if progress is None:
            raise ProgressNotFoundError(f"Progress not found for word: {word_id}")
        return progress
