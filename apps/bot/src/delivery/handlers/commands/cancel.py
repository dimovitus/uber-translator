"""Cancel command — reset FSM and return to main menu."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.handlers.helpers import send_main_menu
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User

router = Router(name="cancel")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, user: User, state: FSMContext, container: Container) -> None:
    current = await state.get_state()
    await state.clear()

    if current is None:
        await message.answer("Нет активного действия для отмены.")
        return

    await message.answer(MenuPresenter.fsm_cancelled())
    await send_main_menu(message, user, container, is_new=False)
