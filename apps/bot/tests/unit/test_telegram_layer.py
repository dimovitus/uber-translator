"""Unit tests for Telegram presenters and keyboards."""

from uuid import uuid4
from datetime import UTC, datetime

from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.menu import MenuPresenter
from domain.entities import User


def _user(first_name: str = "Anna") -> User:
    now = datetime.now(UTC)
    return User(
        id=uuid4(),
        telegram_id=1,
        username="anna",
        first_name=first_name,
        locale="ru",
        created_at=now,
        last_active_at=now,
    )


def test_welcome_new_user():
    text = MenuPresenter.welcome(_user(), is_new=True)
    assert "Добро пожаловать" in text
    assert "Anna" in text


def test_welcome_returning_user():
    text = MenuPresenter.welcome(_user(), is_new=False)
    assert "С возвращением" in text


def test_main_menu_has_five_buttons():
    keyboard = KeyboardFactory.main_menu()
    buttons = [btn for row in keyboard.inline_keyboard for btn in row]
    assert len(buttons) == 5
