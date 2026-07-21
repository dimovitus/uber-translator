"""Game mode text answer handler."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.fsm.states import GameStates
from delivery.handlers.helpers import (
    GAME_INDEX_KEY,
    GAME_TASKS_KEY,
    _deserialize_task,
    advance_game_after_answer,
)
from delivery.presenters.game import GamePresenter
from di.container import Container
from domain.entities import User

router = Router(name="game_messages")

GAME_XP_REWARD = 5


@router.message(GameStates.playing, F.text, ~F.text.startswith("/"))
async def on_game_text_answer(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    data = await state.get_data()
    tasks_data = data.get(GAME_TASKS_KEY, [])
    game_index = int(data.get(GAME_INDEX_KEY, 0))
    if game_index >= len(tasks_data):
        return

    task = _deserialize_task(tasks_data[game_index])
    if not GamePresenter.is_text_answer(task.type):
        await message.answer("Для этого задания используйте кнопки под сообщением.")
        return

    user_answer = (message.text or "").strip()
    if not user_answer:
        await message.answer("Введите непустой ответ.")
        return

    result = container.quiz_engine_service.grade_answer(task, user_answer)
    if result.is_correct:
        await container.gamification_service.award_xp(user.id, GAME_XP_REWARD)

    await advance_game_after_answer(
        message,
        state,
        container,
        user,
        task,
        is_correct=result.is_correct,
        correct_answer=result.correct_answer,
        xp_delta=GAME_XP_REWARD if result.is_correct else 0,
    )
