"""Settings callback handlers."""

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from delivery.fsm.states import SettingsStates
from delivery.keyboards.callbacks import (
    SETTINGS_AI_BACK,
    SETTINGS_AI_DISABLE,
    SETTINGS_AI_CONFIGURE_PREFIX,
    SETTINGS_AI_KEY_PREFIX,
    SETTINGS_AI_URL_PREFIX,
    SETTINGS_AI_MODEL_PREFIX,
    SETTINGS_AI_CLEAR_PREFIX,
    SETTINGS_AI_MENU,
    SETTINGS_AI_SELECT_PREFIX,
    SETTINGS_EDIT_LANGUAGES,
    SETTINGS_TOGGLE_REMINDERS,
)
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.ai_settings import AISettingsPresenter
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import User
from domain.value_objects.ai_provider import AIProviderKind, get_provider_spec

router = Router(name="settings_callbacks")

AI_EDITING_KEY = "ai_editing_provider"


@router.callback_query(F.data == SETTINGS_TOGGLE_REMINDERS)
async def on_toggle_reminders(
    callback: CallbackQuery,
    user: User,
    container: Container,
) -> None:
    settings = await container.settings_service.toggle_reminders(user.id)
    await callback.answer(MenuPresenter.settings_reminders_toggled(settings.reminders_enabled))
    if callback.message:
        await callback.message.edit_text(
            MenuPresenter.settings_summary(settings),
            reply_markup=KeyboardFactory.settings_menu(),
        )


@router.callback_query(F.data == SETTINGS_EDIT_LANGUAGES)
async def on_edit_languages(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SettingsStates.waiting_languages)
    await callback.answer()
    if callback.message:
        await callback.message.answer(
            "Введите языки в формате: родной → изучаемый\n"
            "Например: ru → en\n\n/cancel — отмена",
        )


@router.callback_query(F.data == SETTINGS_AI_MENU)
async def on_ai_menu(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await state.update_data({AI_EDITING_KEY: None})
    settings = await container.settings_service.get(user.id)
    if settings is None:
        await callback.answer(MenuPresenter.generic_error(), show_alert=True)
        return
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(
            AISettingsPresenter.provider_menu_summary(settings),
            reply_markup=KeyboardFactory.ai_provider_menu(settings),
        )


@router.callback_query(F.data == SETTINGS_AI_BACK)
async def on_ai_back(callback: CallbackQuery, user: User, state: FSMContext, container: Container) -> None:
    await on_ai_menu(callback, user, state, container)


@router.callback_query(F.data.startswith(SETTINGS_AI_SELECT_PREFIX))
async def on_ai_select(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_SELECT_PREFIX)
    spec = get_provider_spec(provider_id)

    try:
        settings = await container.settings_service.activate_ai_provider(user.id, provider_id)
    except ValueError:
        label = spec.label if spec else provider_id
        await callback.answer(AISettingsPresenter.provider_not_configured(label), show_alert=True)
        if spec and callback.message:
            settings = await container.settings_service.ensure_ai_profile(user.id, provider_id)
            await state.update_data({AI_EDITING_KEY: provider_id})
            await callback.message.edit_text(
                AISettingsPresenter.provider_detail(settings, provider_id),
                reply_markup=KeyboardFactory.ai_provider_detail(provider_id, settings),
            )
        return

    toast = spec.label if spec else provider_id
    await callback.answer(AISettingsPresenter.provider_selected(toast))
    if callback.message:
        await callback.message.edit_text(
            AISettingsPresenter.provider_menu_summary(settings),
            reply_markup=KeyboardFactory.ai_provider_menu(settings),
        )


@router.callback_query(F.data.startswith(SETTINGS_AI_CONFIGURE_PREFIX))
async def on_ai_configure(
    callback: CallbackQuery,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_CONFIGURE_PREFIX)
    try:
        settings = await container.settings_service.ensure_ai_profile(user.id, provider_id)
    except ValueError:
        await callback.answer("Неизвестный провайдер", show_alert=True)
        return

    await state.update_data({AI_EDITING_KEY: provider_id})
    await callback.answer()
    if callback.message:
        await callback.message.edit_text(
            AISettingsPresenter.provider_detail(settings, provider_id),
            reply_markup=KeyboardFactory.ai_provider_detail(provider_id, settings),
        )


@router.callback_query(F.data.startswith(SETTINGS_AI_KEY_PREFIX))
async def on_ai_key(callback: CallbackQuery, state: FSMContext) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_KEY_PREFIX)
    spec = get_provider_spec(provider_id)
    if spec is None or not spec.api_key_required:
        await callback.answer("Неизвестный провайдер", show_alert=True)
        return
    await state.update_data({AI_EDITING_KEY: provider_id})
    await state.set_state(SettingsStates.waiting_ai_api_key)
    await callback.answer()
    if callback.message:
        await callback.message.answer(AISettingsPresenter.prompt_api_key(spec.label))


@router.callback_query(F.data.startswith(SETTINGS_AI_URL_PREFIX))
async def on_ai_url(callback: CallbackQuery, state: FSMContext, user: User, container: Container) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_URL_PREFIX)
    settings = await container.settings_service.get(user.id)
    spec = get_provider_spec(provider_id)
    if spec is None or not spec.base_url_editable:
        await callback.answer("URL не настраивается для этого провайдера", show_alert=True)
        return
    await state.update_data({AI_EDITING_KEY: provider_id})
    await state.set_state(SettingsStates.waiting_ai_base_url)
    await callback.answer()
    if callback.message and settings:
        from domain.services.ai_profiles import get_profile

        profile = get_profile(settings, provider_id)
        default_url = profile.base_url or spec.default_base_url
        await callback.message.answer(AISettingsPresenter.prompt_base_url(default_url))


@router.callback_query(F.data.startswith(SETTINGS_AI_MODEL_PREFIX))
async def on_ai_model(callback: CallbackQuery, state: FSMContext, user: User, container: Container) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_MODEL_PREFIX)
    settings = await container.settings_service.get(user.id)
    spec = get_provider_spec(provider_id)
    if spec is None or spec.id == AIProviderKind.DEFAULT:
        await callback.answer("Неизвестный провайдер", show_alert=True)
        return
    await state.update_data({AI_EDITING_KEY: provider_id})
    await state.set_state(SettingsStates.waiting_ai_model)
    await callback.answer()
    if callback.message and settings:
        from domain.services.ai_profiles import get_profile

        profile = get_profile(settings, provider_id)
        default_model = profile.model or spec.default_model
        await callback.message.answer(AISettingsPresenter.prompt_model(default_model))


@router.callback_query(F.data == SETTINGS_AI_DISABLE)
async def on_ai_disable(callback: CallbackQuery, user: User, container: Container) -> None:
    settings = await container.settings_service.deactivate_ai_provider(user.id)
    await callback.answer(AISettingsPresenter.provider_disabled())
    if callback.message:
        await callback.message.edit_text(
            AISettingsPresenter.provider_menu_summary(settings),
            reply_markup=KeyboardFactory.ai_provider_menu(settings),
        )


@router.callback_query(F.data.startswith(SETTINGS_AI_CLEAR_PREFIX))
async def on_ai_clear(callback: CallbackQuery, user: User, state: FSMContext, container: Container) -> None:
    provider_id = (callback.data or "").removeprefix(SETTINGS_AI_CLEAR_PREFIX)
    if not provider_id:
        await callback.answer("Провайдер не выбран", show_alert=True)
        return
    settings = await container.settings_service.delete_ai_profile(user.id, provider_id)
    await state.update_data({AI_EDITING_KEY: None})
    await callback.answer(AISettingsPresenter.profile_deleted())
    if callback.message:
        await callback.message.edit_text(
            AISettingsPresenter.provider_menu_summary(settings),
            reply_markup=KeyboardFactory.ai_provider_menu(settings),
        )
