"""Spaced repetition review engine — pure algorithm."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from domain.entities import CardProgress, CardState, ReviewSchedule
from domain.value_objects.review import ReviewGrade

# Fixed interval ladder (days)
REVIEW_INTERVALS = [1, 3, 7, 14, 30, 90]


class ReviewEngine:
    """Computes next review date from current progress and grade."""

    intervals: list[int] = REVIEW_INTERVALS

    def schedule(
        self,
        progress: CardProgress,
        grade: int,
        *,
        reviewed_at: datetime | None = None,
    ) -> ReviewSchedule:
        now = reviewed_at or datetime.now(UTC)
        updated = self._apply(progress, grade, now)

        return ReviewSchedule(
            word_id=updated.card_id,
            due_at=updated.due_at,
            interval_days=updated.interval_days,
            repetitions=updated.repetitions,
            state=updated.state,
            lapses=updated.lapses,
        )

    def apply(
        self,
        progress: CardProgress,
        grade: int,
        *,
        reviewed_at: datetime | None = None,
    ) -> CardProgress:
        now = reviewed_at or datetime.now(UTC)
        return self._apply(progress, grade, now)

    def _apply(self, progress: CardProgress, grade: int, now: datetime) -> CardProgress:
        max_step = len(self.intervals) - 1

        if ReviewGrade.is_success(grade):
            interval_days = self.intervals[min(progress.repetitions, max_step)]
            step = min(progress.repetitions + 1, max_step)
            lapses = progress.lapses
            state = CardState.REVIEW if step >= max_step else CardState.LEARNING
        else:
            interval_days = self.intervals[0]
            step = 0
            lapses = progress.lapses + 1
            state = (
                CardState.RELEARNING
                if progress.repetitions > 0 or progress.state == CardState.REVIEW
                else CardState.LEARNING
            )

        due_at = now + timedelta(days=interval_days)

        return replace(
            progress,
            repetitions=step,
            interval_days=interval_days,
            lapses=lapses,
            state=state,
            due_at=due_at,
            last_reviewed_at=now,
        )
