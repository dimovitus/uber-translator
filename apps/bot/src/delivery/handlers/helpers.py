"""Handler helpers — main menu, quiz and study sessions."""

from __future__ import annotations

import re
import time
from typing import Any
from uuid import UUID

from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from delivery.fsm.states import AddWordStates, DeleteWordStates, FindStates, GameStates, QuizStates, StudyStates
from delivery.handlers.word_enrichment import send_word_examples
from delivery.keyboards.factory import KeyboardFactory
from delivery.presenters.card import CardPresenter
from delivery.presenters.deck import DeckPresenter
from delivery.presenters.game import GamePresenter
from delivery.presenters.learning import LearningPresenter
from delivery.presenters.menu import MenuPresenter
from delivery.presenters.study import StudyPresenter
from delivery.presenters.streak import StreakPresenter
from di.container import Container
from domain.entities import Card, QuizTask, User, WordEntry
from domain.errors import (
    DictionaryError,
    DuplicateWordError,
    EmptyDueCardsError,
    EmptyWordListError,
    ProgressNotFoundError,
    QuizError,
    WordNotFoundError,
)
from domain.services.learning_progress import LearningProgressResult
from domain.value_objects.streak import StreakUpdateResult
from domain.value_objects.quiz import QuizType
from domain.value_objects.review import ReviewGrade
from infrastructure.logging import get_logger

logger = get_logger(__name__)

QUIZ_TASKS_KEY = "quiz_tasks"
QUIZ_INDEX_KEY = "quiz_index"
QUIZ_CORRECT_KEY = "quiz_correct"

GAME_TASKS_KEY = "game_tasks"
GAME_INDEX_KEY = "game_index"
GAME_CORRECT_KEY = "game_correct"
GAME_XP_KEY = "game_xp"
GAME_EXAMPLES_SHOWN_KEY = "game_examples_shown"
LEARNING_CHAIN_KEY = "learning_chain"

STUDY_SESSION_ID_KEY = "study_session_id"
STUDY_CARDS_KEY = "study_cards"
STUDY_INDEX_KEY = "study_index"
STUDY_STARTED_AT_KEY = "study_started_at"

_TERM_TRANSLATION_RE = re.compile(r"^(.+?)\s*[-–—]\s*(.+)$")
MAX_QUICK_ADD_LENGTH = 80


def is_quick_add_text(text: str) -> bool:
    """Plain chat message suitable for auto translate + add to deck."""
    stripped = text.strip()
    if not stripped or stripped.startswith("/"):
        return False
    if "\n" in stripped or len(stripped) > MAX_QUICK_ADD_LENGTH:
        return False
    return any(char.isalpha() for char in stripped)


def parse_word_input(text: str) -> tuple[str, str | None]:
    match = _TERM_TRANSLATION_RE.match(text.strip())
    if match:
        term = match.group(1).strip()
        translation = match.group(2).strip()
        return term, translation or None
    return text.strip(), None


async def send_main_menu(
    message: Message,
    user: User,
    container: Container,
    *,
    is_new: bool = False,
) -> None:
    streak_state, at_risk = await container.gamification_service.get_streak_state(user.id)
    await message.answer(
        MenuPresenter.welcome(
            user,
            is_new=is_new,
            current_streak=streak_state.current_streak,
            streak_at_risk=at_risk,
        ),
        reply_markup=KeyboardFactory.main_menu(),
    )


async def record_streak_activity(
    message: Message,
    user: User,
    container: Container,
) -> StreakUpdateResult:
    result = await container.gamification_service.record_daily_activity(user.id)
    feedback = StreakPresenter.activity_feedback(result)
    if feedback:
        await message.answer(feedback)
    return result


async def send_streak_overview(message: Message, user: User, container: Container) -> None:
    streak = await container.dashboard_service.streak(user.id, days=7)
    _, at_risk = await container.gamification_service.get_streak_state(user.id)
    await message.answer(
        StreakPresenter.overview(streak, at_risk=at_risk),
        reply_markup=KeyboardFactory.main_menu(),
    )


async def send_settings(
    message: Message,
    user: User,
    container: Container,
    *,
    edit: bool = False,
) -> None:
    settings = await container.settings_service.get(user.id)
    if settings is None:
        await message.answer(MenuPresenter.generic_error())
        return
    text = MenuPresenter.settings_summary(settings)
    markup = KeyboardFactory.settings_menu()
    if edit:
        await message.edit_text(text, reply_markup=markup)
    else:
        await message.answer(text, reply_markup=markup)


async def prompt_add_word(message: Message, state: FSMContext) -> None:
    await state.set_state(AddWordStates.waiting_term)
    await message.answer(MenuPresenter.fsm_prompt_add_word())


async def add_word_from_text(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
    text: str,
    *,
    show_menu: bool = True,
) -> bool:
    term, translation = parse_word_input(text)
    if not term:
        await message.answer("Введите непустое слово.")
        return False

    try:
        entry = await container.dictionary_service.add_word(
            user.id,
            term,
            translation=translation,
        )
    except DuplicateWordError:
        existing = await container.dictionary_service.search(user.id, term, limit=1)
        if existing:
            entry = existing[0]
            await message.answer(MenuPresenter.word_translation(entry))
            await send_word_examples(
                message,
                container,
                user,
                term=entry.term,
                translation=entry.translation,
            )
        else:
            await message.answer(f"Слово «{term}» уже есть в этой колоде.")
        return False
    except DictionaryError as exc:
        await message.answer(str(exc) or MenuPresenter.generic_error())
        return False
    except ValueError as exc:
        await message.answer(str(exc))
        return False

    await state.clear()
    await message.answer(MenuPresenter.word_added(entry))
    await send_word_examples(
        message,
        container,
        user,
        term=entry.term,
        translation=entry.translation,
    )
    await record_streak_activity(message, user, container)
    if show_menu:
        await send_main_menu(message, user, container, is_new=False)
    return True


async def send_decks_menu(message: Message, user: User, container: Container) -> None:
    decks = await container.deck_service.list_decks(user.id)
    if not decks:
        await message.answer(
            "📚 У вас пока нет колод.\n\n"
            "Отправьте слово в чат — создастся «Мой словарь», "
            "или нажмите «➕ Новая колода».",
            reply_markup=KeyboardFactory.deck_list([]),
        )
        return

    await message.answer(
        DeckPresenter.decks_menu_title(),
        reply_markup=KeyboardFactory.deck_list(decks),
    )


async def send_deck_words_page(
    message: Message,
    user: User,
    container: Container,
    deck_id: UUID,
    page: int = 0,
    *,
    edit: bool = False,
) -> None:
    deck = await container.deck_service.get_deck(user.id, deck_id)
    page_size = DeckPresenter.PAGE_SIZE
    total = deck.card_count
    total_pages = max(1, (total + page_size - 1) // page_size) if total else 1
    page = max(0, min(page, total_pages - 1))

    words = await container.dictionary_service.list_words(
        user.id,
        deck_id=deck_id,
        limit=page_size,
        offset=page * page_size,
    )
    progress_map = await container.learning_progress_service.get_progress_map(
        user.id,
        [word.id for word in words],
    )
    text = DeckPresenter.words_page(
        deck,
        words,
        page=page,
        total=total,
        page_size=page_size,
        progress_map=progress_map,
    )
    keyboard = KeyboardFactory.deck_words_nav(
        deck_id,
        words,
        page=page,
        total_pages=total_pages,
    )

    if edit:
        await message.edit_text(text, reply_markup=keyboard)
    else:
        await message.answer(text, reply_markup=keyboard)


async def prompt_delete_word(message: Message, state: FSMContext) -> None:
    await state.set_state(DeleteWordStates.waiting_term)
    await message.answer(MenuPresenter.fsm_prompt_delete_word())


async def send_delete_word_picker(
    message: Message,
    user: User,
    container: Container,
) -> None:
    words = await container.dictionary_service.list_words(user.id, limit=20)
    if not words:
        await message.answer(
            "📚 Словарь пуст — удалять нечего.",
            reply_markup=KeyboardFactory.main_menu(),
        )
        return

    await message.answer(
        MenuPresenter.delete_word_picker(count=len(words)),
        reply_markup=KeyboardFactory.word_delete_options(words),
    )


async def delete_word_from_text(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
    text: str,
) -> bool:
    term = text.strip()
    if not term:
        await message.answer("Введите непустое слово.")
        return False

    try:
        entry = await container.dictionary_service.delete_word_by_term(user.id, term)
    except WordNotFoundError:
        await message.answer(f"Слово «{term}» не найдено в колоде.")
        return False
    except DictionaryError as exc:
        await message.answer(str(exc))
        return False

    await state.clear()
    await message.answer(
        MenuPresenter.word_deleted(entry),
        reply_markup=KeyboardFactory.main_menu(),
    )
    return True


async def send_my_words(message: Message, user: User, container: Container) -> None:
    words = await container.dictionary_service.list_words(user.id, limit=50)
    await message.answer(
        MenuPresenter.words_list(words, limit=20),
        reply_markup=KeyboardFactory.main_menu(),
    )


async def send_find_results(
    message: Message,
    user: User,
    container: Container,
    query: str,
) -> None:
    normalized = query.strip()
    if not normalized:
        await message.answer("Введите непустой запрос.")
        return

    words = await container.dictionary_service.search(user.id, normalized, limit=20)
    await message.answer(
        MenuPresenter.search_results(normalized, words),
        reply_markup=KeyboardFactory.main_menu(),
    )


async def prompt_find(message: Message, state: FSMContext) -> None:
    await state.set_state(FindStates.waiting_query)
    await message.answer(MenuPresenter.fsm_prompt_find())


async def send_stats(message: Message, user: User, container: Container) -> None:
    stats = await container.dashboard_service.statistics(user.id)
    retention = await container.dashboard_service.retention(user.id)
    problems = await container.dashboard_service.errors(user.id, limit=3)
    streak = await container.dashboard_service.streak(user.id, days=7)
    await message.answer(
        MenuPresenter.statistics_full(stats, retention, problems, streak),
        reply_markup=KeyboardFactory.main_menu(),
    )


async def run_quiz(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    words = await container.dictionary_service.list_words(user.id, limit=20)
    try:
        await start_quiz_session(message, state, container, words)
    except EmptyWordListError:
        await message.answer(
            MenuPresenter.quiz_empty_words(),
            reply_markup=KeyboardFactory.main_menu(),
        )
    except QuizError as exc:
        await message.answer(str(exc) or MenuPresenter.generic_error())


async def words_for_learning(
    container: Container,
    user: User,
    *,
    limit: int = 100,
) -> list[WordEntry]:
    words = await container.dictionary_service.list_words(user.id, limit=limit)
    return await container.learning_progress_service.filter_active_words(user.id, words)


async def run_learning(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    all_words = await container.dictionary_service.list_words(user.id, limit=100)
    if not all_words:
        await message.answer(
            LearningPresenter.empty_words(),
            reply_markup=KeyboardFactory.main_menu(),
        )
        return

    active_words = await container.learning_progress_service.filter_active_words(user.id, all_words)

    try:
        start = await container.study_service.start_session(user.id, deck_id=None)
        if not start.cards:
            raise EmptyDueCardsError("No due cards")

        await state.set_state(StudyStates.reviewing)
        await state.update_data(
            {
                STUDY_SESSION_ID_KEY: str(start.session.id),
                STUDY_CARDS_KEY: [_serialize_card(card) for card in start.cards],
                STUDY_INDEX_KEY: 0,
                STUDY_STARTED_AT_KEY: time.monotonic(),
                LEARNING_CHAIN_KEY: True,
            },
        )
        await send_current_study_card(
            message,
            state,
            header_prefix=LearningPresenter.start_with_review(card_count=len(start.cards)),
        )
    except EmptyDueCardsError:
        await state.clear()
        if not active_words:
            await message.answer(
                LearningPresenter.all_words_learned(),
                reply_markup=KeyboardFactory.main_menu(),
            )
            return

        try:
            await start_game_session(
                message,
                state,
                container,
                user,
                active_words,
                start_note="Карточек к повторению нет — сразу к заданиям.",
            )
        except EmptyWordListError:
            await message.answer(
                LearningPresenter.all_words_learned(),
                reply_markup=KeyboardFactory.main_menu(),
            )
        except QuizError as exc:
            await message.answer(str(exc) or MenuPresenter.generic_error())
    except Exception:
        logger.exception("run_learning failed")
        await state.clear()
        await message.answer(MenuPresenter.generic_error())


async def run_game(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)


async def run_review(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)


async def run_review_with_quiz_fallback(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> None:
    await run_learning(message, user, state, container)


def _serialize_task(task: QuizTask) -> dict[str, Any]:
    return {
        "id": str(task.id),
        "word_id": str(task.word_id),
        "type": task.type,
        "prompt": task.prompt,
        "correct_answer": task.correct_answer,
        "options": task.options,
        "hint": task.hint,
        "audio_url": task.audio_url,
        "context": task.context,
    }


def _deserialize_task(data: dict[str, Any]) -> QuizTask:
    return QuizTask(
        id=UUID(data["id"]),
        word_id=UUID(data["word_id"]),
        type=data["type"],
        prompt=data["prompt"],
        correct_answer=data["correct_answer"],
        options=list(data.get("options") or []),
        hint=data.get("hint"),
        audio_url=data.get("audio_url"),
        context=data.get("context"),
    )


async def start_quiz_session(
    message: Message,
    state: FSMContext,
    container: Container,
    words: list[WordEntry],
) -> None:
    session = container.quiz_engine_service.create_quiz(
        words,
        [QuizType.MULTIPLE_CHOICE],
        count=min(5, len(words)),
    )
    if not session.tasks:
        from domain.errors import EmptyWordListError

        raise EmptyWordListError("No quiz tasks generated")

    await state.set_state(QuizStates.answering)
    await state.update_data(
        {
            QUIZ_TASKS_KEY: [_serialize_task(task) for task in session.tasks],
            QUIZ_INDEX_KEY: 0,
            QUIZ_CORRECT_KEY: 0,
        },
    )
    await send_current_quiz_question(message, state)


async def send_current_quiz_question(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    tasks_data = data.get(QUIZ_TASKS_KEY, [])
    index = int(data.get(QUIZ_INDEX_KEY, 0))

    if index >= len(tasks_data):
        correct = int(data.get(QUIZ_CORRECT_KEY, 0))
        await state.clear()
        await message.answer(
            MenuPresenter.quiz_summary(correct=correct, total=len(tasks_data)),
            reply_markup=KeyboardFactory.main_menu(),
        )
        return

    task = _deserialize_task(tasks_data[index])
    text = MenuPresenter.quiz_question(
        task.prompt,
        index=index + 1,
        total=len(tasks_data),
        hint=task.hint,
    )
    if task.options:
        await message.answer(text, reply_markup=KeyboardFactory.quiz_options(task.options))
    else:
        await message.answer(text)


async def advance_quiz_after_answer(
    message: Message,
    state: FSMContext,
    container: Container,
    user: User,
    task: QuizTask,
    *,
    is_correct: bool,
    correct_answer: str,
) -> None:
    learning: LearningProgressResult | None = None
    if is_correct:
        learning = await container.learning_progress_service.record_correct(user.id, task.word_id)
    else:
        learning = await container.learning_progress_service.record_incorrect(user.id, task.word_id)
    await record_streak_activity(message, user, container)

    data = await state.get_data()
    correct_count = int(data.get(QUIZ_CORRECT_KEY, 0))
    if is_correct:
        correct_count += 1

    index = int(data.get(QUIZ_INDEX_KEY, 0)) + 1
    await state.update_data({QUIZ_INDEX_KEY: index, QUIZ_CORRECT_KEY: correct_count})
    await message.answer(
        MenuPresenter.quiz_answer_feedback(
            is_correct=is_correct,
            correct_answer=correct_answer,
            learning=learning,
        ),
    )
    await send_current_quiz_question(message, state)


async def start_game_session(
    message: Message,
    state: FSMContext,
    container: Container,
    user: User,
    words: list[WordEntry],
    *,
    start_note: str | None = None,
) -> None:
    session = container.game_mode_service.create_session(words)
    if not session.tasks:
        raise EmptyWordListError("No game tasks generated")

    await state.set_state(GameStates.playing)
    await state.update_data(
        {
            GAME_TASKS_KEY: [_serialize_task(task) for task in session.tasks],
            GAME_INDEX_KEY: 0,
            GAME_CORRECT_KEY: 0,
            GAME_XP_KEY: 0,
            GAME_EXAMPLES_SHOWN_KEY: [],
        },
    )
    await send_current_game_question(
        message,
        state,
        container,
        user,
        header_prefix=GamePresenter.session_header(
            task_count=len(session.tasks),
            word_count=session.word_count,
            note=start_note,
        ),
    )


async def send_current_game_question(
    message: Message,
    state: FSMContext,
    container: Container,
    user: User,
    *,
    header_prefix: str | None = None,
) -> None:
    data = await state.get_data()
    tasks_data = data.get(GAME_TASKS_KEY, [])
    index = int(data.get(GAME_INDEX_KEY, 0))

    if index >= len(tasks_data):
        correct = int(data.get(GAME_CORRECT_KEY, 0))
        xp_earned = int(data.get(GAME_XP_KEY, 0))
        await state.clear()
        await message.answer(
            GamePresenter.summary(correct=correct, total=len(tasks_data), xp_earned=xp_earned),
            reply_markup=KeyboardFactory.main_menu(),
        )
        return

    task = _deserialize_task(tasks_data[index])
    term: str | None = None
    try:
        word = await container.dictionary_service.get_word(user.id, task.word_id)
        term = word.term
    except WordNotFoundError:
        pass

    text = GamePresenter.question(
        task.type,
        task.prompt,
        index=index + 1,
        total=len(tasks_data),
        hint=task.hint,
        term=term,
    )
    if header_prefix and index == 0:
        text = f"{header_prefix}\n\n{text}"
    if task.options:
        await message.answer(text, reply_markup=KeyboardFactory.game_options(task.options))
    elif header_prefix and index == 0:
        await message.answer(text, reply_markup=KeyboardFactory.main_menu())
    else:
        await message.answer(text)


async def resolve_task_answer_display(
    container: Container,
    user: User,
    task: QuizTask,
) -> str:
    if task.type == QuizType.TRUE_FALSE.value:
        word = await container.dictionary_service.get_word(user.id, task.word_id)
        return f"«{word.term}» — {word.translation}"
    return task.correct_answer


async def handle_learning_dont_know(
    message: Message,
    user: User,
    state: FSMContext,
    container: Container,
) -> bool:
    data = await state.get_data()
    tasks_data = data.get(GAME_TASKS_KEY, [])
    game_index = int(data.get(GAME_INDEX_KEY, 0))
    if game_index >= len(tasks_data):
        await message.answer("Сейчас нет активного задания.")
        return False

    task = _deserialize_task(tasks_data[game_index])
    try:
        correct_answer = await resolve_task_answer_display(container, user, task)
    except WordNotFoundError:
        correct_answer = task.correct_answer

    scheduled = False
    try:
        await container.review_engine_service.review_word(
            user.id,
            task.word_id,
            ReviewGrade.AGAIN,
        )
        scheduled = True
    except (WordNotFoundError, ProgressNotFoundError):
        scheduled = False

    await advance_game_after_answer(
        message,
        state,
        container,
        user,
        task,
        is_correct=False,
        correct_answer=correct_answer,
        xp_delta=0,
        feedback=GamePresenter.dont_know_feedback(correct_answer, scheduled=scheduled),
    )
    return True


async def advance_game_after_answer(
    message: Message,
    state: FSMContext,
    container: Container,
    user: User,
    task: QuizTask,
    *,
    is_correct: bool,
    correct_answer: str,
    xp_delta: int = 0,
    feedback: str | None = None,
) -> None:
    learning: LearningProgressResult | None = None
    if is_correct:
        learning = await container.learning_progress_service.record_correct(user.id, task.word_id)
    else:
        learning = await container.learning_progress_service.record_incorrect(user.id, task.word_id)
    await record_streak_activity(message, user, container)

    data = await state.get_data()
    correct_count = int(data.get(GAME_CORRECT_KEY, 0))
    xp_earned = int(data.get(GAME_XP_KEY, 0))
    if is_correct:
        correct_count += 1
        xp_earned += xp_delta

    index = int(data.get(GAME_INDEX_KEY, 0)) + 1
    shown_ids = list(data.get(GAME_EXAMPLES_SHOWN_KEY, []))
    word_key = str(task.word_id)

    await state.update_data(
        {
            GAME_INDEX_KEY: index,
            GAME_CORRECT_KEY: correct_count,
            GAME_XP_KEY: xp_earned,
        },
    )
    await message.answer(
        feedback
        if feedback is not None
        else GamePresenter.answer_feedback(
            is_correct=is_correct,
            correct_answer=correct_answer,
            learning=learning,
        ),
    )

    if word_key not in shown_ids:
        try:
            word = await container.dictionary_service.get_word(user.id, task.word_id)
            sent = await send_word_examples(
                message,
                container,
                user,
                term=word.term,
                translation=word.translation,
                show_translation=True,
            )
            if sent:
                shown_ids.append(word_key)
                await state.update_data({GAME_EXAMPLES_SHOWN_KEY: shown_ids})
        except WordNotFoundError:
            pass

    await send_current_game_question(message, state, container, user)


def _serialize_card(card: Card) -> dict[str, Any]:
    return {
        "id": str(card.id),
        "deck_id": str(card.deck_id),
        "term": card.term,
        "translation": card.translation,
        "example_sentence": card.example_sentence,
        "phonetic": card.phonetic,
        "audio_url": card.audio_url,
        "created_at": card.created_at.isoformat(),
        "tags": list(card.tags),
    }


def _deserialize_card(data: dict[str, Any]) -> Card:
    from datetime import datetime

    return Card(
        id=UUID(data["id"]),
        deck_id=UUID(data["deck_id"]),
        term=data["term"],
        translation=data["translation"],
        example_sentence=data.get("example_sentence"),
        phonetic=data.get("phonetic"),
        audio_url=data.get("audio_url"),
        created_at=datetime.fromisoformat(data["created_at"]),
        tags=list(data.get("tags") or []),
    )


async def start_study_session(
    message: Message,
    state: FSMContext,
    container: Container,
    user_id: UUID,
) -> None:
    start = await container.study_service.start_session(user_id, deck_id=None)
    if not start.cards:
        from domain.errors import EmptyDueCardsError

        raise EmptyDueCardsError("No due cards")

    await state.set_state(StudyStates.reviewing)
    await state.update_data(
        {
            STUDY_SESSION_ID_KEY: str(start.session.id),
            STUDY_CARDS_KEY: [_serialize_card(card) for card in start.cards],
            STUDY_INDEX_KEY: 0,
            STUDY_STARTED_AT_KEY: time.monotonic(),
        },
    )
    await send_current_study_card(message, state)


async def send_current_study_card(
    message: Message,
    state: FSMContext,
    *,
    header_prefix: str | None = None,
) -> None:
    data = await state.get_data()
    cards_data = data.get(STUDY_CARDS_KEY, [])
    index = int(data.get(STUDY_INDEX_KEY, 0))

    if index >= len(cards_data):
        return

    card = _deserialize_card(cards_data[index])
    data = await state.get_data()
    in_learning = bool(data.get(LEARNING_CHAIN_KEY))
    if in_learning:
        progress = LearningPresenter.review_progress(index + 1, len(cards_data))
    else:
        progress = StudyPresenter.format_progress(index + 1, len(cards_data))
    body = f"{progress}\n\n{CardPresenter.format_front(card)}"
    if header_prefix and index == 0:
        body = f"{header_prefix}\n\n{body}"
    await message.answer(
        body,
        reply_markup=KeyboardFactory.study_grades(),
    )


async def advance_study_after_grade(
    message: Message,
    state: FSMContext,
    *,
    interval_days: int,
    card: Card,
    learning: LearningProgressResult | None = None,
) -> None:
    feedback = StudyPresenter.grade_saved(interval_days=interval_days, learning=learning)
    await message.answer(
        f"{CardPresenter.format_back(card)}\n\n{feedback}",
    )
    data = await state.get_data()
    index = int(data.get(STUDY_INDEX_KEY, 0)) + 1
    await state.update_data({STUDY_INDEX_KEY: index, STUDY_STARTED_AT_KEY: time.monotonic()})
    await send_current_study_card(message, state)


async def finish_study_session(
    message: Message,
    state: FSMContext,
    container: Container,
    user_id: UUID,
    *,
    user: User | None = None,
) -> None:
    data = await state.get_data()
    chain_to_game = bool(data.get(LEARNING_CHAIN_KEY))
    session_id_raw = data.get(STUDY_SESSION_ID_KEY)

    session = None
    if session_id_raw is not None:
        session = await container.study_service.finish_session(UUID(session_id_raw), user_id)

    if chain_to_game and user is not None:
        if session is not None:
            await message.answer(StudyPresenter.format_session_summary(session))
        words = await words_for_learning(container, user, limit=100)
        try:
            await start_game_session(
                message,
                state,
                container,
                user,
                words,
                start_note="Повторение завершено.",
            )
        except EmptyWordListError:
            await state.clear()
            await message.answer(
                LearningPresenter.all_words_learned(),
                reply_markup=KeyboardFactory.main_menu(),
            )
        except QuizError as exc:
            await state.clear()
            await message.answer(str(exc) or MenuPresenter.generic_error())
        return

    await state.clear()

    if session is None:
        await message.answer(MenuPresenter.main_menu_hint(), reply_markup=KeyboardFactory.main_menu())
        return

    await message.answer(
        StudyPresenter.format_session_summary(session),
        reply_markup=KeyboardFactory.main_menu(),
    )
