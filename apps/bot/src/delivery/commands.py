"""Telegram bot command definitions."""

from aiogram.types import BotCommand

BOT_COMMANDS: list[BotCommand] = [
    BotCommand(command="start", description="Запуск и главное меню"),
    BotCommand(command="help", description="Справка по командам"),
    BotCommand(command="add", description="Добавить слово"),
    BotCommand(command="delete", description="Удалить слово"),
    BotCommand(command="find", description="Найти слово"),
    BotCommand(command="my", description="Мои слова"),
    BotCommand(command="quiz", description="Короткая викторина"),
    BotCommand(command="learn", description="Начать обучение"),
    BotCommand(command="game", description="Начать обучение"),
    BotCommand(command="review", description="Начать обучение"),
    BotCommand(command="stats", description="Статистика"),
    BotCommand(command="streak", description="Серия дней"),
    BotCommand(command="settings", description="Настройки"),
    BotCommand(command="ai", description="AI-подсказки"),
    BotCommand(command="reminder", description="Превью напоминания"),
    BotCommand(command="menu", description="Главное меню"),
    BotCommand(command="cancel", description="Отменить действие"),
]
