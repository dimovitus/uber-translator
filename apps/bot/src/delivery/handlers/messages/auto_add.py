"""Auto-add words from plain chat messages (no command needed)."""

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.handlers.helpers import add_word_from_text, is_quick_add_text
from di.container import Container
from domain.entities import User

router = Router(name="auto_add_messages")


@router.message(StateFilter(None), F.text)
async def on_quick_add_word(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    text = message.text or ""
    if not is_quick_add_text(text):
        return

    await add_word_from_text(
        message,
        user,
        state,
        container,
        text,
        show_menu=False,
    )
