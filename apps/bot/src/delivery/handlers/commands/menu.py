"""Menu command handler."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.handlers.helpers import send_main_menu
from di.container import Container
from domain.entities import User

router = Router(name="menu")


@router.message(Command("menu"))
async def cmd_menu(message: Message, user: User, state: FSMContext, container: Container) -> None:
    await state.clear()
    await send_main_menu(message, user, container, is_new=False)
