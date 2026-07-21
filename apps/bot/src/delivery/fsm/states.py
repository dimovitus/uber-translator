"""FSM state groups."""

from aiogram.fsm.state import State, StatesGroup


class AddWordStates(StatesGroup):
    waiting_term = State()


class CreateDeckStates(StatesGroup):
    waiting_name = State()


class QuizStates(StatesGroup):
    answering = State()


class GameStates(StatesGroup):
    playing = State()


class StudyStates(StatesGroup):
    reviewing = State()


class SettingsStates(StatesGroup):
    waiting_languages = State()
    waiting_ai_api_key = State()
    waiting_ai_base_url = State()
    waiting_ai_model = State()


class FindStates(StatesGroup):
    waiting_query = State()


class DeleteWordStates(StatesGroup):
    waiting_term = State()
