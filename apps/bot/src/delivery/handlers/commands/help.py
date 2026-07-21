"""Help command handler."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter

router = Router(name="help")


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        MenuPresenter.help_text(),
        reply_markup=KeyboardFactory.main_menu(),
    )
