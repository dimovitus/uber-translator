"""Reminder preview command."""

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User

router = Router(name="reminder")


@router.message(Command("reminder"))
async def cmd_reminder_preview(message: Message, user: User, container: Container) -> None:
    preview = await container.notification_engine_service.preview_reminder(user.id)
    if preview is None:
        await message.answer(
            "Напоминания выключены или настройки не найдены.",
            reply_markup=KeyboardFactory.main_menu(),
        )
        return

    await message.answer(
        f"{preview.title}\n\n{preview.message}\n\n"
        f"К повторению: {preview.due_cards_count}",
        reply_markup=KeyboardFactory.main_menu(),
    )
