"""AI slash command handler."""

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.ai import AIPresenter
from delivery.presenters.menu import MenuPresenter
from di.container import Container
from domain.entities import AIWordContext, User
from domain.errors import AIError
from shared.lang import is_cyrillic, normalize_lang, orient_word_pair

router = Router(name="ai_commands")

_ACTIONS = {
    "examples": "examples",
    "explain": "explanation",
    "explanation": "explanation",
    "mnemonic": "mnemonic",
    "similar": "similar_words",
    "idioms": "idioms",
}


def normalize_ai_term(raw: str) -> str:
    """Strip placeholder brackets copied from help text, e.g. '<hello>' -> 'hello'."""
    term = raw.strip()
    if len(term) >= 2 and term[0] == "<" and term[-1] == ">":
        term = term[1:-1].strip()
    return term


@router.message(Command("ai"))
async def cmd_ai(
    message: Message,
    command: CommandObject,
    user: User,
    container: Container,
) -> None:
    ai_service = await container.ai_engine_for_user(user.id)
    if ai_service is None:
        await message.answer(AIPresenter.unavailable(), reply_markup=KeyboardFactory.main_menu())
        return

    args = (command.args or "").strip()
    if not args:
        await message.answer(AIPresenter.usage(), reply_markup=KeyboardFactory.main_menu())
        return

    parts = args.split(maxsplit=1)
    action_key = parts[0].lower()
    if action_key not in _ACTIONS or len(parts) < 2:
        await message.answer(AIPresenter.usage(), reply_markup=KeyboardFactory.main_menu())
        return

    term = normalize_ai_term(parts[1])
    if not term:
        await message.answer(AIPresenter.usage(), reply_markup=KeyboardFactory.main_menu())
        return

    try:
        context = await _resolve_word_context(container, user, term)
        method_name = _ACTIONS[action_key]
        service = ai_service

        if method_name == "examples":
            result = await service.examples(context)
            text = AIPresenter.examples(result)
        elif method_name == "explanation":
            result = await service.explanation(context)
            text = AIPresenter.explanation(result)
        elif method_name == "mnemonic":
            result = await service.mnemonic(context)
            text = AIPresenter.mnemonic(result)
        elif method_name == "similar_words":
            result = await service.similar_words(context)
            text = AIPresenter.similar_words(result)
        else:
            result = await service.idioms(context)
            text = AIPresenter.idioms(result)
    except AIError as exc:
        await message.answer(AIPresenter.error(str(exc)), reply_markup=KeyboardFactory.main_menu())
        return
    except Exception:
        await message.answer(MenuPresenter.generic_error(), reply_markup=KeyboardFactory.main_menu())
        return

    await message.answer(text, reply_markup=KeyboardFactory.main_menu())


async def _resolve_word_context(container: Container, user: User, term: str) -> AIWordContext:
    matches = await container.dictionary_service.search(user.id, term, limit=1)
    settings = await container.settings_service.get(user.id)
    source_lang = settings.learning_language if settings else "en"
    target_lang = settings.native_language if settings else "ru"

    if matches:
        entry = matches[0]
        return AIWordContext(
            term=entry.term,
            translation=entry.translation,
            source_lang=source_lang,
            target_lang=target_lang,
        )

    native = normalize_lang(target_lang)
    learning = normalize_lang(source_lang)
    translation = term

    if is_cyrillic(term):
        src_lang, tgt_lang = native, learning
    else:
        src_lang, tgt_lang = learning, native

    try:
        result = await container.translation_service.translate_with_cache(term, src_lang, tgt_lang)
        if result.text.strip():
            translation = result.text.strip()
    except Exception:
        pass

    oriented_term, oriented_translation = orient_word_pair(
        term,
        translation,
        native=native,
        learning=learning,
    )
    return AIWordContext(
        term=oriented_term,
        translation=oriented_translation,
        source_lang=source_lang,
        target_lang=target_lang,
    )
