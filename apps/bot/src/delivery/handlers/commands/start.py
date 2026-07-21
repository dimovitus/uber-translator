"""Start command handler."""

from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.handlers.helpers import send_main_menu
from di.container import Container
from domain.entities import User

router = Router(name="start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
    is_new_user: bool,
) -> None:
    await state.clear()
    await send_main_menu(message, user, container, is_new=is_new_user)
