"""Deck browsing callback handlers."""

from uuid import UUID

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.fsm.states import CreateDeckStates
from delivery.handlers.helpers import send_deck_words_page
from delivery.keyboards.callbacks import DECK_BACK, DECK_CREATE, DECK_NOOP, DECK_OPEN_PREFIX
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.deck import DeckPresenter
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User
from domain.errors import DeckNotFoundError, ForbiddenError

router = Router(name="deck_callbacks")


def _parse_deck_open(data: str) -> tuple[UUID, int] | None:
    payload = data.removeprefix(DECK_OPEN_PREFIX)
    if ":" not in payload:
        return None
    deck_id_raw, page_raw = payload.rsplit(":", maxsplit=1)
    try:
        return UUID(deck_id_raw), int(page_raw)
    except (ValueError, AttributeError):
        return None


@router.callback_query(F.data == DECK_BACK)
async def on_deck_back(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is None:
        return

    decks = await container.deck_service.list_decks(user.id)
    text = (
        DeckPresenter.decks_menu_title()
        if decks
        else (
            "📚 У вас пока нет колод.\n\n"
            "Отправьте слово в чат — создастся «Мой словарь»."
        )
    )
    await callback.message.edit_text(
        text,
        reply_markup=KeyboardFactory.deck_list(decks),
    )


@router.callback_query(F.data.startswith(DECK_OPEN_PREFIX))
async def on_deck_open(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    if callback.message is None or callback.data is None:
        return

    parsed = _parse_deck_open(callback.data)
    if parsed is None:
        await callback.answer("Неверная колода.")
        return

    deck_id, page = parsed
    await state.clear()

    try:
        await send_deck_words_page(
            callback.message,
            user,
            container,
            deck_id,
            page,
            edit=True,
        )
    except (DeckNotFoundError, ForbiddenError):
        await callback.answer("Колода не найдена.", show_alert=True)
        return

    await callback.answer()


@router.callback_query(F.data == DECK_CREATE)
async def on_deck_create(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if callback.message is None:
        return

    await state.set_state(CreateDeckStates.waiting_name)
    await callback.message.answer(MenuPresenter.fsm_prompt_create_deck())


@router.callback_query(F.data == DECK_NOOP)
async def on_deck_noop(callback: CallbackQuery) -> None:
    await callback.answer()
