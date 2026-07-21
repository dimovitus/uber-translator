"""Dashboard read repository port."""

from datetime import datetime
from typing import Protocol
from uuid import UUID

from domain.entities import ReviewLog, StudySession
from domain.value_objects.dashboard import ProblemCard


class IDashboardRepository(Protocol):
    async def count_cards(self, user_id: UUID) -> int: ...

    async def count_study_sessions(self, user_id: UUID) -> int: ...

    async def get_state_counts(self, user_id: UUID) -> dict[str, int]: ...

    async def get_progress_metrics(self, user_id: UUID) -> tuple[float, int, int]:
        """Returns (avg_interval_days, total_lapses, cards_with_progress)."""

    async def get_grade_counts(self, user_id: UUID, since: datetime | None = None) -> dict[int, int]: ...

    async def count_reviews(self, user_id: UUID, since: datetime | None = None) -> int: ...

    async def count_successful_reviews(self, user_id: UUID, since: datetime | None = None) -> int: ...

    async def get_review_logs_since(self, user_id: UUID, since: datetime) -> list[ReviewLog]: ...

    async def get_sessions_since(self, user_id: UUID, since: datetime) -> list[StudySession]: ...

    async def get_problem_cards(self, user_id: UUID, limit: int) -> list[ProblemCard]: ...
