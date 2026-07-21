"""AI content formatting."""

from domain.entities import (
    AIExamplesResult,
    AIExplanationResult,
    AIIdiomsResult,
    AIMnemonicResult,
    AISimilarWordsResult,
)


class AIPresenter:
    @staticmethod
    def provider_disabled() -> str:
        return "AI отключён."

    @staticmethod
    def unavailable() -> str:
        return (
            "AI недоступен.\n\n"
            "Подключите провайдера: ⚙️ Настройки → 🤖 Подключения AI"
        )

    @staticmethod
    def usage() -> str:
        return (
            "Использование:\n"
            "/ai examples слово\n"
            "/ai explain слово\n"
            "/ai mnemonic слово\n"
            "/ai similar слово\n"
            "/ai idioms слово\n\n"
            "Пример: /ai explain conclusion"
        )

    @staticmethod
    def error(message: str | None = None) -> str:
        if message:
            return f"❌ {message}"
        return "❌ Не удалось получить ответ от AI. Проверьте API-ключ и попробуйте позже."

    @staticmethod
    def examples(result: AIExamplesResult) -> str:
        parts: list[str] = []
        if result.transcription:
            parts.append(f"🔤 Транскрипция: {result.transcription}")
        example_lines = "\n".join(f"• {item}" for item in result.examples)
        parts.append(f"📚 Примеры:\n{example_lines}")
        return "\n\n".join(parts)

    @staticmethod
    def explanation(result: AIExplanationResult) -> str:
        return f"💡 Объяснение:\n{result.text}"

    @staticmethod
    def mnemonic(result: AIMnemonicResult) -> str:
        return f"🧠 Мнемоника:\n{result.text}"

    @staticmethod
    def similar_words(result: AISimilarWordsResult) -> str:
        words = ", ".join(result.words)
        return f"🔗 Похожие слова:\n{words}"

    @staticmethod
    def idioms(result: AIIdiomsResult) -> str:
        lines = [f"• {item.idiom} — {item.meaning}" for item in result.idioms]
        return "🗣 Идиомы:\n" + "\n".join(lines)
