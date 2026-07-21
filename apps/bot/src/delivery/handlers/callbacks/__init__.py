"""Callback query handlers."""

from delivery.handlers.callbacks.menu import router as menu_router
from delivery.handlers.callbacks.quiz import router as quiz_router
from delivery.handlers.callbacks.settings import router as settings_router
from delivery.handlers.callbacks.study import router as study_router

__all__ = ["menu_router", "quiz_router", "settings_router", "study_router"]
