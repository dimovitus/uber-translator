"""Quiz answer callback handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.fsm.states import QuizStates
from delivery.handlers.helpers import (
    QUIZ_INDEX_KEY,
    QUIZ_TASKS_KEY,
    _deserialize_task,
    advance_quiz_after_answer,
)
from delivery.keyboards.callbacks import QUIZ_PICK_PREFIX
from di.container import Container
from domain.entities import User

router = Router(name="quiz_callbacks")


@router.callback_query(QuizStates.answering, F.data.startswith(QUIZ_PICK_PREFIX))
async def on_quiz_pick(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    if callback.message is None or callback.data is None:
        return

    try:
        option_index = int(callback.data.removeprefix(QUIZ_PICK_PREFIX))
    except ValueError:
        await callback.answer("Неверный ответ.")
        return

    data = await state.get_data()
    tasks_data = data.get(QUIZ_TASKS_KEY, [])
    quiz_index = int(data.get(QUIZ_INDEX_KEY, 0))
    if quiz_index >= len(tasks_data):
        await callback.answer()
        return

    task = _deserialize_task(tasks_data[quiz_index])
    if option_index < 0 or option_index >= len(task.options):
        await callback.answer("Неверный ответ.")
        return

    user_answer = task.options[option_index]
    result = container.quiz_engine_service.grade_answer(task, user_answer)
    if result.is_correct:
        await container.gamification_service.award_xp(user.id, 5)
    await callback.answer("Принято!")
    await advance_quiz_after_answer(
        callback.message,
        state,
        container,
        user,
        task,
        is_correct=result.is_correct,
        correct_answer=result.correct_answer,
    )
