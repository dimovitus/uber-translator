"""Prompt templates for AI provider requests."""

from domain.entities import AIWordContext


def _word_line(context: AIWordContext) -> str:
    return (
        f'Word: "{context.term}" ({context.source_lang})\n'
        f'Translation: "{context.translation}" ({context.target_lang})'
    )


def _target_script(lang: str) -> str:
    normalized = lang.lower().split("-", maxsplit=1)[0]
    if normalized == "ru":
        return "Cyrillic (Russian letters)"
    if normalized == "en":
        return "Latin letters"
    return f"letters typical for {lang}"


def examples_prompt(context: AIWordContext) -> str:
    script = _target_script(context.target_lang)
    return (
        f"{_word_line(context)}\n\n"
        f'Write approximate pronunciation of the source word "{context.term}" '
        f"using {script}.\n"
        "Generate exactly 3 natural example sentences using the word in context.\n"
        'Return JSON only: {"transcription": "...", "examples": ["...", "...", "..."]}'
    )


def explanation_prompt(context: AIWordContext) -> str:
    return (
        f"{_word_line(context)}\n\n"
        "Explain the meaning and typical usage of this word in 2-3 short sentences.\n"
        f"Write the explanation in {context.target_lang}."
    )


def mnemonic_prompt(context: AIWordContext) -> str:
    return (
        f"{_word_line(context)}\n\n"
        "Create a short, memorable mnemonic to help learn this word.\n"
        "One or two sentences maximum."
    )


def similar_words_prompt(context: AIWordContext) -> str:
    return (
        f"{_word_line(context)}\n\n"
        "List 5 similar or related words in the source language.\n"
        'Return JSON only: {"words": ["word1", "word2", "word3", "word4", "word5"]}'
    )


def idioms_prompt(context: AIWordContext) -> str:
    return (
        f"{_word_line(context)}\n\n"
        "List up to 3 common idioms or fixed expressions related to this word.\n"
        'Return JSON only: {"idioms": [{"idiom": "...", "meaning": "..."}]}'
    )
