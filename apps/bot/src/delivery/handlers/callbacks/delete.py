"""Delete word callback handlers."""

from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.keyboards.callbacks import DELETE_WORD_PREFIX
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User
from domain.errors import WordNotFoundError

router = Router(name="delete_callbacks")


@router.callback_query(F.data.startswith(DELETE_WORD_PREFIX))
async def on_delete_word_pick(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    if callback.message is None or callback.data is None:
        return

    word_id_raw = callback.data.removeprefix(DELETE_WORD_PREFIX)
    try:
        word_id = UUID(word_id_raw)
    except ValueError:
        await callback.answer("Неверный идентификатор слова.")
        return

    try:
        entry = await container.dictionary_service.get_word(user.id, word_id)
        await container.dictionary_service.delete_word(user.id, word_id)
    except WordNotFoundError:
        await callback.answer("Слово уже удалено или не найдено.", show_alert=True)
        return

    await state.clear()
    await callback.answer("Удалено")
    await callback.message.answer(
        MenuPresenter.word_deleted(entry),
        reply_markup=KeyboardFactory.main_menu(),
    )
