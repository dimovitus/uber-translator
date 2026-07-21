"""Don't know command during learning tasks."""

from aiogram import Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.fsm.states import GameStates
from delivery.handlers.helpers import handle_learning_dont_know
from di.container import Container
from domain.entities import User

router = Router(name="dontknow_command")


@router.message(StateFilter(GameStates.playing), Command("dontknow"))
async def cmd_dontknow(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await handle_learning_dont_know(message, user, state, container)
