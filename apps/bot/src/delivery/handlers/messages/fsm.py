"""FSM message handlers — dictionary, deck, settings, and search flows."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.fsm.states import AddWordStates, CreateDeckStates, DeleteWordStates, FindStates, SettingsStates
from delivery.handlers.helpers import (
    add_word_from_text,
    delete_word_from_text,
    send_find_results,
    send_main_menu,
)
from delivery.handlers.callbacks.settings import AI_EDITING_KEY
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.ai_settings import AISettingsPresenter
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User
from domain.errors import DictionaryError

router = Router(name="fsm_messages")


@router.message(AddWordStates.waiting_term, F.text)
async def on_add_word_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await add_word_from_text(message, user, state, container, message.text or "")


@router.message(DeleteWordStates.waiting_term, F.text)
async def on_delete_word_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await delete_word_from_text(message, user, state, container, message.text or "")


@router.message(FindStates.waiting_query, F.text)
async def on_find_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    query = (message.text or "").strip()
    if not query:
        await message.answer("Введите непустой запрос.")
        return
    await state.clear()
    await send_find_results(message, user, container, query)


@router.message(CreateDeckStates.waiting_name, F.text)
async def on_create_deck_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    name = (message.text or "").strip()
    if not name:
        await message.answer("Введите название колоды.")
        return

    settings = await container.user_service.get_settings(user.id)
    source_lang = settings.native_language if settings else "ru"
    target_lang = settings.learning_language if settings else "en"

    try:
        deck = await container.deck_service.create_deck(
            user.id,
            name,
            source_lang,
            target_lang,
        )
    except DictionaryError as exc:
        await message.answer(str(exc) or MenuPresenter.generic_error())
        return

    await state.clear()
    await message.answer(MenuPresenter.deck_created(deck))
    await send_main_menu(message, user, container, is_new=False)


@router.message(SettingsStates.waiting_languages, F.text)
async def on_settings_languages_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    raw = (message.text or "").strip()
    if "→" in raw:
        native, learning = [part.strip() for part in raw.split("→", maxsplit=1)]
    elif "->" in raw:
        native, learning = [part.strip() for part in raw.split("->", maxsplit=1)]
    else:
        await message.answer("Используйте формат: ru → en")
        return

    if not native or not learning:
        await message.answer("Укажите оба языка.")
        return

    settings = await container.settings_service.update_languages(
        user.id,
        native_language=native,
        learning_language=learning,
    )
    await state.clear()
    await message.answer(
        MenuPresenter.settings_summary(settings),
        reply_markup=KeyboardFactory.settings_menu(),
    )


async def _finish_ai_field_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
    *,
    toast: str,
    provider_id: str,
) -> None:
    settings = await container.settings_service.get(user.id)
    await state.set_state(None)
    if settings is None:
        await message.answer(MenuPresenter.generic_error())
        return
    await message.answer(toast)
    await message.answer(
        AISettingsPresenter.provider_detail(settings, provider_id),
        reply_markup=KeyboardFactory.ai_provider_detail(provider_id, settings),
    )


@router.message(SettingsStates.waiting_ai_api_key, F.text)
async def on_ai_api_key_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    data = await state.get_data()
    provider_id = data.get(AI_EDITING_KEY)
    if not provider_id:
        await message.answer("Сначала выберите провайдера в настройках AI.")
        await state.clear()
        return
    api_key = (message.text or "").strip()
    if not api_key:
        await message.answer("Введите непустой API-ключ.")
        return
    try:
        await message.delete()
    except Exception:
        pass
    await container.settings_service.update_ai_api_key(user.id, provider_id, api_key)
    await _finish_ai_field_input(
        message,
        user,
        state,
        container,
        toast=AISettingsPresenter.api_key_saved(),
        provider_id=provider_id,
    )


@router.message(SettingsStates.waiting_ai_base_url, F.text)
async def on_ai_base_url_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    data = await state.get_data()
    provider_id = data.get(AI_EDITING_KEY)
    if not provider_id:
        await message.answer("Сначала выберите провайдера в настройках AI.")
        await state.clear()
        return
    base_url = (message.text or "").strip()
    if not base_url:
        await message.answer("Введите непустой URL.")
        return
    await container.settings_service.update_ai_base_url(user.id, provider_id, base_url)
    await _finish_ai_field_input(
        message,
        user,
        state,
        container,
        toast=AISettingsPresenter.base_url_saved(),
        provider_id=provider_id,
    )


@router.message(SettingsStates.waiting_ai_model, F.text)
async def on_ai_model_input(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    data = await state.get_data()
    provider_id = data.get(AI_EDITING_KEY)
    if not provider_id:
        await message.answer("Сначала выберите провайдера в настройках AI.")
        await state.clear()
        return
    model = (message.text or "").strip()
    if not model:
        await message.answer("Введите название модели.")
        return
    await container.settings_service.update_ai_model(user.id, provider_id, model)
    await _finish_ai_field_input(
        message,
        user,
        state,
        container,
        toast=AISettingsPresenter.model_saved(),
        provider_id=provider_id,
    )
