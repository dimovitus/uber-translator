"""User-facing slash commands."""

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.handlers.helpers import (
    add_word_from_text,
    delete_word_from_text,
    prompt_add_word,
    prompt_find,
    run_learning,
    run_quiz,
    send_delete_word_picker,
    send_find_results,
    send_my_words,
    send_settings,
    send_stats,
    send_streak_overview,
)
from di.container import Container
from domain.entities import User

router = Router(name="user_commands")


@router.message(Command("settings"))
async def cmd_settings(message: Message, user: User, container: Container) -> None:
    await send_settings(message, user, container)


@router.message(Command("add"))
async def cmd_add(
    message: Message,
    command: CommandObject,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    args = (command.args or "").strip()
    if args:
        await add_word_from_text(message, user, state, container, args)
        return
    await prompt_add_word(message, state)


@router.message(Command("delete"))
async def cmd_delete(
    message: Message,
    command: CommandObject,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    args = (command.args or "").strip()
    if args:
        await delete_word_from_text(message, user, state, container, args)
        return

    await state.clear()
    await send_delete_word_picker(message, user, container)


@router.message(Command("find"))
async def cmd_find(
    message: Message,
    command: CommandObject,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    query = (command.args or "").strip()
    if query:
        await send_find_results(message, user, container, query)
        return
    await prompt_find(message, state)


@router.message(Command("my"))
async def cmd_my(message: Message, user: User, container: Container) -> None:
    await send_my_words(message, user, container)


@router.message(Command("quiz"))
async def cmd_quiz(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_quiz(message, user, state, container)


@router.message(Command("learn"))
async def cmd_learn(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)


@router.message(Command("game"))
async def cmd_game(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)


@router.message(Command("stats"))
async def cmd_stats(message: Message, user: User, container: Container) -> None:
    await send_stats(message, user, container)


@router.message(Command("streak"))
async def cmd_streak(message: Message, user: User, container: Container) -> None:
    await send_streak_overview(message, user, container)


@router.message(Command("review"))
async def cmd_review(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)
