"""Inline and reply keyboard builders."""

from uuid import UUID

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from delivery.keyboards.callbacks import (
    DECK_BACK,
    DECK_CREATE,
    DECK_NOOP,
    DECK_OPEN_PREFIX,
    DELETE_WORD_PREFIX,
    GAME_PICK_PREFIX,
    MAIN_MENU,
    MENU_DECKS,
    MENU_ADD_WORD,
    MENU_LEARN,
    MENU_SETTINGS,
    MENU_STATS,
    QUIZ_PICK_PREFIX,
    SETTINGS_EDIT_LANGUAGES,
    SETTINGS_TOGGLE_REMINDERS,
    SETTINGS_AI_MENU,
    SETTINGS_AI_SELECT_PREFIX,
    SETTINGS_AI_CONFIGURE_PREFIX,
    SETTINGS_AI_KEY_PREFIX,
    SETTINGS_AI_URL_PREFIX,
    SETTINGS_AI_MODEL_PREFIX,
    SETTINGS_AI_CLEAR_PREFIX,
    SETTINGS_AI_DISABLE,
    SETTINGS_AI_BACK,
    STUDY_GRADE_PREFIX,
)
from delivery.presenters.deck import DeckPresenter
from domain.entities import Deck, UserSettings, WordEntry
from domain.services.ai_profiles import list_configured_providers
from domain.value_objects.ai_provider import AIProviderKind, get_provider_spec, list_user_providers
from domain.value_objects.review import ReviewGrade

class KeyboardFactory:
    @staticmethod
    def main_menu() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="📚 Мои колоды", callback_data=MENU_DECKS),
                    InlineKeyboardButton(text="➕ Добавить слово", callback_data=MENU_ADD_WORD),
                ],
                [
                    InlineKeyboardButton(text="🎯 Начать обучение", callback_data=MENU_LEARN),
                ],
                [
                    InlineKeyboardButton(text="📊 Статистика", callback_data=MENU_STATS),
                    InlineKeyboardButton(text="⚙️ Настройки", callback_data=MENU_SETTINGS),
                ],
            ],
        )

    @staticmethod
    def game_options(options: list[str]) -> InlineKeyboardMarkup:
        buttons = [
            InlineKeyboardButton(text=option, callback_data=f"{GAME_PICK_PREFIX}{index}")
            for index, option in enumerate(options)
        ]
        rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def quiz_options(options: list[str]) -> InlineKeyboardMarkup:
        buttons = [
            InlineKeyboardButton(text=option, callback_data=f"{QUIZ_PICK_PREFIX}{index}")
            for index, option in enumerate(options)
        ]
        rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def study_grades() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Again", callback_data=f"{STUDY_GRADE_PREFIX}{ReviewGrade.AGAIN}"),
                    InlineKeyboardButton(text="Hard", callback_data=f"{STUDY_GRADE_PREFIX}{ReviewGrade.HARD}"),
                ],
                [
                    InlineKeyboardButton(text="Good", callback_data=f"{STUDY_GRADE_PREFIX}{ReviewGrade.GOOD}"),
                    InlineKeyboardButton(text="Easy", callback_data=f"{STUDY_GRADE_PREFIX}{ReviewGrade.EASY}"),
                ],
            ],
        )

    @staticmethod
    def deck_list(decks: list[Deck]) -> InlineKeyboardMarkup:
        rows: list[list[InlineKeyboardButton]] = [
            [
                InlineKeyboardButton(
                    text=DeckPresenter.deck_button_label(deck),
                    callback_data=f"{DECK_OPEN_PREFIX}{deck.id}:0",
                ),
            ]
            for deck in decks
        ]
        rows.append([InlineKeyboardButton(text="➕ Новая колода", callback_data=DECK_CREATE)])
        rows.append([InlineKeyboardButton(text="◀️ Меню", callback_data=MAIN_MENU)])
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def deck_words_nav(
        deck_id: UUID,
        words: list[WordEntry],
        *,
        page: int,
        total_pages: int,
    ) -> InlineKeyboardMarkup:
        rows: list[list[InlineKeyboardButton]] = []

        if total_pages > 1:
            nav: list[InlineKeyboardButton] = []
            if page > 0:
                nav.append(
                    InlineKeyboardButton(
                        text="◀️ Назад",
                        callback_data=f"{DECK_OPEN_PREFIX}{deck_id}:{page - 1}",
                    ),
                )
            nav.append(
                InlineKeyboardButton(
                    text=f"{page + 1}/{total_pages}",
                    callback_data=DECK_NOOP,
                ),
            )
            if page < total_pages - 1:
                nav.append(
                    InlineKeyboardButton(
                        text="Вперёд ▶️",
                        callback_data=f"{DECK_OPEN_PREFIX}{deck_id}:{page + 1}",
                    ),
                )
            rows.append(nav)

        if words:
            delete_row = [
                InlineKeyboardButton(
                    text=f"🗑 {entry.term[:20]}",
                    callback_data=f"{DELETE_WORD_PREFIX}{entry.id}",
                )
                for entry in words[:3]
            ]
            rows.append(delete_row)

        rows.append(
            [
                InlineKeyboardButton(text="📚 Колоды", callback_data=DECK_BACK),
                InlineKeyboardButton(text="◀️ Меню", callback_data=MAIN_MENU),
            ],
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def word_delete_options(words: list) -> InlineKeyboardMarkup:
        buttons = [
            InlineKeyboardButton(
                text=f"🗑 {entry.term}",
                callback_data=f"{DELETE_WORD_PREFIX}{entry.id}",
            )
            for entry in words
        ]
        rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def settings_menu() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="🔔 Переключить напоминания",
                        callback_data=SETTINGS_TOGGLE_REMINDERS,
                    ),
                ],
                [
                    InlineKeyboardButton(
                        text="🌐 Изменить языки",
                        callback_data=SETTINGS_EDIT_LANGUAGES,
                    ),
                ],
                [
                    InlineKeyboardButton(
                        text="🤖 Подключения AI",
                        callback_data=SETTINGS_AI_MENU,
                    ),
                ],
            ],
        )

    @staticmethod
    def ai_provider_menu(settings: UserSettings) -> InlineKeyboardMarkup:
        rows: list[list[InlineKeyboardButton]] = []
        configured = list_configured_providers(settings)
        active = settings.ai_provider

        for provider_id in configured:
            spec = get_provider_spec(provider_id)
            if spec is None:
                continue
            prefix = "✅ " if provider_id == active else "▶️ "
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"{prefix}{spec.label}",
                        callback_data=f"{SETTINGS_AI_SELECT_PREFIX}{provider_id}",
                    ),
                ],
            )

        if active:
            rows.append(
                [
                    InlineKeyboardButton(
                        text="❌ Отключить AI",
                        callback_data=SETTINGS_AI_DISABLE,
                    ),
                ],
            )

        configure_specs = list_user_providers()
        row: list[InlineKeyboardButton] = []
        for spec in configure_specs:
            suffix = " ✓" if spec.id in configured else ""
            row.append(
                InlineKeyboardButton(
                    text=f"⚙️ {spec.label}{suffix}",
                    callback_data=f"{SETTINGS_AI_CONFIGURE_PREFIX}{spec.id}",
                ),
            )
            if len(row) == 2:
                rows.append(row)
                row = []
        if row:
            rows.append(row)

        rows.append([InlineKeyboardButton(text="◀️ Настройки", callback_data=MENU_SETTINGS)])
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @staticmethod
    def ai_provider_detail(provider_id: str, settings: UserSettings) -> InlineKeyboardMarkup:
        spec = get_provider_spec(provider_id)
        rows: list[list[InlineKeyboardButton]] = []

        if spec and spec.id != AIProviderKind.DEFAULT:
            configured = list_configured_providers(settings)
            if provider_id in configured:
                rows.append(
                    [
                        InlineKeyboardButton(
                            text="✅ Выбрать это подключение",
                            callback_data=f"{SETTINGS_AI_SELECT_PREFIX}{provider_id}",
                        ),
                    ],
                )
            if spec.api_key_required:
                rows.append(
                    [
                        InlineKeyboardButton(
                            text="🔑 API-ключ",
                            callback_data=f"{SETTINGS_AI_KEY_PREFIX}{provider_id}",
                        ),
                    ],
                )
            if spec.base_url_editable:
                rows.append(
                    [
                        InlineKeyboardButton(
                            text="🔗 Base URL",
                            callback_data=f"{SETTINGS_AI_URL_PREFIX}{provider_id}",
                        ),
                    ],
                )
            rows.append(
                [
                    InlineKeyboardButton(
                        text="🧠 Модель",
                        callback_data=f"{SETTINGS_AI_MODEL_PREFIX}{provider_id}",
                    ),
                ],
            )
            rows.append(
                [
                    InlineKeyboardButton(
                        text="🗑 Удалить подключение",
                        callback_data=f"{SETTINGS_AI_CLEAR_PREFIX}{provider_id}",
                    ),
                ],
            )

        rows.append([InlineKeyboardButton(text="◀️ К списку", callback_data=SETTINGS_AI_BACK)])
        return InlineKeyboardMarkup(inline_keyboard=rows)
