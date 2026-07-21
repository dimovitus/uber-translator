"""Word mastery progress — correct answer counter and learned state."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta

from domain.entities import CardProgress, CardState
from shared.defaults import LEARNED_CORRECT_THRESHOLD

LEARNED_DUE_OFFSET = timedelta(days=36500)


@dataclass(frozen=True)
class LearningProgressResult:
    correct_answers: int
    threshold: int
    just_learned: bool = False
    demoted_from_learned: bool = False


class LearningProgressEngine:
    """Pure logic for tracking mastery via correct answers."""

    threshold: int = LEARNED_CORRECT_THRESHOLD

    def record_correct(
        self,
        progress: CardProgress,
        *,
        now: datetime | None = None,
    ) -> tuple[CardProgress, LearningProgressResult]:
        reviewed_at = now or datetime.now(UTC)
        if progress.state == CardState.LEARNED:
            return progress, LearningProgressResult(
                correct_answers=progress.correct_answers,
                threshold=self.threshold,
            )

        new_count = progress.correct_answers + 1
        if new_count >= self.threshold:
            updated = replace(
                progress,
                correct_answers=new_count,
                state=CardState.LEARNED,
                learned_at=reviewed_at,
                due_at=reviewed_at + LEARNED_DUE_OFFSET,
            )
            return updated, LearningProgressResult(
                correct_answers=new_count,
                threshold=self.threshold,
                just_learned=True,
            )

        updated = replace(progress, correct_answers=new_count)
        return updated, LearningProgressResult(
            correct_answers=new_count,
            threshold=self.threshold,
        )

    def record_incorrect(self, progress: CardProgress) -> tuple[CardProgress, LearningProgressResult]:
        demoted = progress.state == CardState.LEARNED
        if demoted:
            updated = replace(
                progress,
                correct_answers=0,
                state=CardState.RELEARNING,
                learned_at=None,
            )
        else:
            updated = replace(progress, correct_answers=0)

        return updated, LearningProgressResult(
            correct_answers=0,
            threshold=self.threshold,
            demoted_from_learned=demoted,
        )
