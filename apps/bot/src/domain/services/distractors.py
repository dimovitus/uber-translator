"""Plausible wrong-answer generation when the word pool is small."""

from __future__ import annotations

import random

from domain.entities import WordEntry
from shared.lang import is_cyrillic, is_latin

_ENGLISH_FALLBACK = [
    "accept",
    "adapt",
    "achieve",
    "approach",
    "assume",
    "capture",
    "collect",
    "combine",
    "compare",
    "confirm",
    "consider",
    "contain",
    "create",
    "define",
    "deliver",
    "describe",
    "develop",
    "discover",
    "explain",
    "improve",
    "include",
    "observe",
    "perform",
    "predict",
    "prevent",
    "produce",
    "provide",
    "receive",
    "reflect",
    "remember",
    "replace",
    "require",
    "respond",
    "support",
    "understand",
]

_RUSSIAN_FALLBACK = [
    "принять",
    "адаптировать",
    "достичь",
    "подход",
    "предполагать",
    "захватить",
    "собрать",
    "объединить",
    "сравнить",
    "подтвердить",
    "рассмотреть",
    "содержать",
    "создать",
    "определить",
    "доставить",
    "описать",
    "развивать",
    "обнаружить",
    "объяснить",
    "улучшить",
    "включать",
    "наблюдать",
    "выполнять",
    "предсказать",
    "предотвратить",
    "производить",
    "обеспечивать",
    "получать",
    "отражать",
    "помнить",
    "заменить",
    "требовать",
    "отвечать",
    "поддерживать",
    "понимать",
]

_TERM_SUFFIXES = ("ed", "ing", "tion", "sion", "ment", "ness", "ly", "able", "ive", "er")
_TERM_PREFIXES = ("re", "un", "dis", "mis", "over", "under", "pre")


def normalize(text: str) -> str:
    return text.strip().casefold()


def match_case(template: str, value: str) -> str:
    if not template:
        return value
    if template[0].isupper():
        return value[:1].upper() + value[1:]
    return value


def term_variants(term: str) -> list[str]:
    base = term.strip()
    if not base:
        return []

    lower = base.lower()
    variants: list[str] = []

    for suffix in _TERM_SUFFIXES:
        candidate = f"{lower}{suffix}"
        if candidate != lower:
            variants.append(match_case(base, candidate))

    for prefix in _TERM_PREFIXES:
        candidate = f"{prefix}{lower}"
        if candidate != lower:
            variants.append(match_case(base, candidate))

    if len(lower) > 4:
        variants.append(match_case(base, lower[:-1]))

    unique: list[str] = []
    seen: set[str] = set()
    for item in variants:
        key = normalize(item)
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def pick_distractors(
    correct: str,
    pool_values: list[str],
    *,
    count: int,
    fallback_words: list[str],
    variant_source: str | None = None,
) -> list[str]:
    correct_key = normalize(correct)
    selected: list[str] = []
    seen: set[str] = {correct_key}

    def add(value: str) -> None:
        key = normalize(value)
        if not value.strip() or key in seen:
            return
        seen.add(key)
        selected.append(value.strip())

    pool_unique = list(dict.fromkeys(pool_values))
    random.shuffle(pool_unique)
    for value in pool_unique:
        add(value)
        if len(selected) >= count:
            return selected[:count]

    if variant_source:
        for value in term_variants(variant_source):
            add(value)
            if len(selected) >= count:
                return selected[:count]

    fallback = list(fallback_words)
    random.shuffle(fallback)
    for value in fallback:
        add(match_case(correct, value) if correct[:1].isupper() else value)
        if len(selected) >= count:
            return selected[:count]

    return selected[:count]


def pick_translation_distractors(word: WordEntry, pool: list[WordEntry], count: int) -> list[str]:
    term_key = normalize(word.term)
    pool_values = [
        item.translation
        for item in pool
        if item.id != word.id
        and normalize(item.translation) != normalize(word.translation)
        and is_cyrillic(item.translation)
        and normalize(item.translation) != term_key
        and not is_latin(item.translation)
    ]
    return pick_distractors(
        word.translation,
        pool_values,
        count=count,
        fallback_words=_RUSSIAN_FALLBACK,
    )


def build_russian_choice_options(word: WordEntry, pool: list[WordEntry], *, count: int = 4) -> list[str]:
    """Build `count` multiple-choice options: only Russian translations, never the English term."""
    distractor_count = max(count - 1, 1)
    distractors = pick_translation_distractors(word, pool, count=distractor_count + 2)
    options: list[str] = []
    seen: set[str] = set()
    term_key = normalize(word.term)

    def add(value: str) -> None:
        key = normalize(value)
        if not is_cyrillic(value) or key in seen or key == term_key:
            return
        seen.add(key)
        options.append(value.strip())

    for distractor in distractors:
        add(distractor)
        if len(options) >= distractor_count:
            break

    add(word.translation)
    random.shuffle(options)
    return options[:count]


def pick_term_distractors(word: WordEntry, pool: list[WordEntry], count: int) -> list[str]:
    pool_values = [
        item.term
        for item in pool
        if item.id != word.id and normalize(item.term) != normalize(word.term)
    ]
    return pick_distractors(
        word.term,
        pool_values,
        count=count,
        fallback_words=_ENGLISH_FALLBACK,
        variant_source=word.term,
    )
