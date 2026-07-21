"""Track word mastery via cumulative correct answers."""

from __future__ import annotations

from uuid import UUID

from application.gamification.service import GamificationService
from domain.entities import CardProgress, CardState, WordEntry
from domain.errors import ProgressNotFoundError
from domain.ports import ICardProgressRepository
from domain.services.learning_progress import LearningProgressEngine, LearningProgressResult
from domain.value_objects.review import ReviewGrade


class LearningProgressService:
    def __init__(
        self,
        progress_repo: ICardProgressRepository,
        gamification_service: GamificationService,
        engine: LearningProgressEngine | None = None,
    ) -> None:
        self._progress_repo = progress_repo
        self._gamification_service = gamification_service
        self._engine = engine or LearningProgressEngine()

    async def record_correct(self, user_id: UUID, card_id: UUID) -> LearningProgressResult:
        progress = await self._require_progress(user_id, card_id)
        updated, result = self._engine.record_correct(progress)
        if result.just_learned:
            await self._gamification_service.record_word_learned(user_id)
        await self._progress_repo.upsert(updated)
        return result

    async def record_incorrect(self, user_id: UUID, card_id: UUID) -> LearningProgressResult:
        progress = await self._require_progress(user_id, card_id)
        updated, result = self._engine.record_incorrect(progress)
        await self._progress_repo.upsert(updated)
        return result

    async def record_from_grade(self, user_id: UUID, card_id: UUID, grade: int) -> LearningProgressResult:
        if ReviewGrade.is_success(grade):
            return await self.record_correct(user_id, card_id)
        return await self.record_incorrect(user_id, card_id)

    async def filter_active_words(self, user_id: UUID, words: list[WordEntry]) -> list[WordEntry]:
        if not words:
            return []

        learned_ids = await self._progress_repo.find_learned_card_ids(user_id)
        if not learned_ids:
            return words
        return [word for word in words if word.id not in learned_ids]

    async def get_progress_map(
        self,
        user_id: UUID,
        card_ids: list[UUID],
    ) -> dict[UUID, CardProgress]:
        return await self._progress_repo.find_by_user_and_cards(user_id, card_ids)

    async def _require_progress(self, user_id: UUID, card_id: UUID) -> CardProgress:
        progress = await self._progress_repo.find_by_user_and_card(user_id, card_id)
        if progress is None:
            raise ProgressNotFoundError(f"Progress not found for word: {card_id}")
        return progress
