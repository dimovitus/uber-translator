"""Main menu callback handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.handlers.helpers import (
    prompt_add_word,
    run_learning,
    send_decks_menu,
    send_settings,
    send_stats,
)
from delivery.keyboards.callbacks import (
    MAIN_MENU,
    MENU_ADD_WORD,
    MENU_DECKS,
    MENU_LEARN,
    MENU_SETTINGS,
    MENU_STATS,
)
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User

router = Router(name="menu_callbacks")


@router.callback_query(F.data == MAIN_MENU)
async def on_main_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(
            MenuPresenter.main_menu_hint(),
            reply_markup=KeyboardFactory.main_menu(),
        )


@router.callback_query(F.data == MENU_DECKS)
async def on_decks(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is None:
        return

    await send_decks_menu(callback.message, user, container)


@router.callback_query(F.data == MENU_ADD_WORD)
async def on_add_word(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    if callback.message:
        await prompt_add_word(callback.message, state)


@router.callback_query(F.data == MENU_LEARN)
async def on_learn(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await callback.answer()
    if callback.message is None:
        return

    await run_learning(callback.message, user, state, container)


@router.callback_query(F.data == MENU_STATS)
async def on_stats(
    callback: CallbackQuery,
    user: User,
    container: Container,
) -> None:
    await callback.answer()
    if callback.message is None:
        return

    await send_stats(callback.message, user, container)


@router.callback_query(F.data == MENU_SETTINGS)
async def on_settings(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is None:
        return

    await send_settings(callback.message, user, container, edit=True)
