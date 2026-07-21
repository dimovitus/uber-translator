"""Language code normalization helpers."""


def normalize_lang(code: str) -> str:
    normalized = code.strip().lower()
    if normalized in {"auto", "detect"}:
        return "auto"
    return normalized.split("-", maxsplit=1)[0]


def is_cyrillic(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return False
    cyrillic_count = sum(1 for char in letters if "\u0400" <= char <= "\u04FF")
    return cyrillic_count / len(letters) >= 0.5


def is_latin(text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return False
    latin_count = sum(1 for char in letters if char.isascii())
    return latin_count / len(letters) >= 0.5


def orient_word_pair(
    term: str,
    translation: str,
    *,
    native: str,
    learning: str,
) -> tuple[str, str]:
    """Place learning language in term and native language in translation."""
    term = term.strip()
    translation = translation.strip()
    native = normalize_lang(native)
    learning = normalize_lang(learning)

    if native == learning:
        return term, translation

    # ru native + en learning (default bot setup)
    if native == "ru" and learning == "en":
        if is_cyrillic(term) and is_latin(translation):
            return translation, term
        return term, translation

    # en native + ru learning
    if native == "en" and learning == "ru":
        if is_latin(term) and is_cyrillic(translation):
            return translation, term
        return term, translation

    return term, translation


def is_valid_study_pair(
    term: str,
    translation: str,
    *,
    native: str = "ru",
    learning: str = "en",
) -> bool:
    """Term and translation must be in opposite languages (e.g. en + ru)."""
    term = term.strip()
    translation = translation.strip()
    if not term or not translation:
        return False
    if term.casefold() == translation.casefold():
        return False

    native = normalize_lang(native)
    learning = normalize_lang(learning)

    if native == "ru" and learning == "en":
        return is_latin(term) and is_cyrillic(translation)
    if native == "en" and learning == "ru":
        return is_cyrillic(term) and is_latin(translation)

    return term.casefold() != translation.casefold()


def filter_valid_word_entries(
    words: list,
    *,
    native: str = "ru",
    learning: str = "en",
) -> list:
    return [
        word
        for word in words
        if is_valid_study_pair(word.term, word.translation, native=native, learning=learning)
    ]
