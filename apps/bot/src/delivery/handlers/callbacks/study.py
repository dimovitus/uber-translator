"""SRS study grade callback handlers."""

import time
from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.fsm.states import StudyStates
from delivery.handlers.helpers import (
    STUDY_CARDS_KEY,
    STUDY_INDEX_KEY,
    STUDY_SESSION_ID_KEY,
    STUDY_STARTED_AT_KEY,
    _deserialize_card,
    advance_study_after_grade,
    finish_study_session,
    record_streak_activity,
)
from delivery.keyboards.callbacks import STUDY_GRADE_PREFIX
from di.container import Container
from domain.entities import User

router = Router(name="study_callbacks")


@router.callback_query(StudyStates.reviewing, F.data.startswith(STUDY_GRADE_PREFIX))
async def on_study_grade(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    if callback.message is None or callback.data is None:
        return

    try:
        grade = int(callback.data.removeprefix(STUDY_GRADE_PREFIX))
    except ValueError:
        await callback.answer("Неверная оценка.")
        return

    data = await state.get_data()
    cards_data = data.get(STUDY_CARDS_KEY, [])
    index = int(data.get(STUDY_INDEX_KEY, 0))
    session_id_raw = data.get(STUDY_SESSION_ID_KEY)
    started_at = float(data.get(STUDY_STARTED_AT_KEY, 0))

    if index >= len(cards_data) or session_id_raw is None:
        await callback.answer()
        await finish_study_session(callback.message, state, container, user.id, user=user)
        return

    card = _deserialize_card(cards_data[index])
    response_time_ms = max(0, int((time.monotonic() - started_at) * 1000))

    schedule = await container.study_service.review_card(
        user.id,
        UUID(session_id_raw),
        card.id,
        grade,
        response_time_ms,
    )

    await callback.answer("Сохранено")
    await record_streak_activity(callback.message, user, container)
    await advance_study_after_grade(
        callback.message,
        state,
        interval_days=schedule.schedule.interval_days,
        card=card,
        learning=schedule.learning,
    )

    updated = await state.get_data()
    if int(updated.get(STUDY_INDEX_KEY, 0)) >= len(cards_data):
        await finish_study_session(callback.message, state, container, user.id, user=user)
