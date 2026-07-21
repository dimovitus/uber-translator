"""Game mode callback handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.fsm.states import GameStates
from delivery.handlers.helpers import (
    GAME_INDEX_KEY,
    GAME_TASKS_KEY,
    _deserialize_task,
    advance_game_after_answer,
)
from delivery.keyboards.callbacks import GAME_PICK_PREFIX
from di.container import Container
from domain.entities import User

router = Router(name="game_callbacks")

GAME_XP_REWARD = 5


@router.callback_query(GameStates.playing, F.data.startswith(GAME_PICK_PREFIX))
async def on_game_pick(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    if callback.message is None or callback.data is None:
        return

    try:
        option_index = int(callback.data.removeprefix(GAME_PICK_PREFIX))
    except ValueError:
        await callback.answer("Неверный ответ.")
        return

    data = await state.get_data()
    tasks_data = data.get(GAME_TASKS_KEY, [])
    game_index = int(data.get(GAME_INDEX_KEY, 0))
    if game_index >= len(tasks_data):
        await callback.answer()
        return

    task = _deserialize_task(tasks_data[game_index])
    if option_index < 0 or option_index >= len(task.options):
        await callback.answer("Неверный ответ.")
        return

    user_answer = task.options[option_index]
    result = container.quiz_engine_service.grade_answer(task, user_answer)
    if result.is_correct:
        await container.gamification_service.award_xp(user.id, GAME_XP_REWARD)

    await callback.answer("Принято!")
    await advance_game_after_answer(
        callback.message,
        state,
        container,
        user,
        task,
        is_correct=result.is_correct,
        correct_answer=result.correct_answer,
        xp_delta=GAME_XP_REWARD if result.is_correct else 0,
    )
