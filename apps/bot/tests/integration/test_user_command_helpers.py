"""Integration tests for user command helpers."""

import pytest

from delivery.handlers.helpers import parse_word_input, send_find_results, send_my_words


class MessageRecorder:
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def answer(self, text: str, **kwargs) -> None:
        self.messages.append(text)


@pytest.mark.asyncio
async def test_send_my_words_with_dictionary(dictionary_service):
    service, user = dictionary_service
    await service.add_word(user.id, "alpha", translation="альфа")

    recorder = MessageRecorder()

    class FakeContainer:
        dictionary_service = service

    await send_my_words(recorder, user, FakeContainer())  # type: ignore[arg-type]
    assert any("alpha" in msg for msg in recorder.messages)


@pytest.mark.asyncio
async def test_send_find_results(dictionary_service):
    service, user = dictionary_service
    await service.add_word(user.id, "beta", translation="бета")

    recorder = MessageRecorder()

    class FakeContainer:
        dictionary_service = service

    await send_find_results(recorder, user, FakeContainer(), "бет")  # type: ignore[arg-type]
    assert any("beta" in msg for msg in recorder.messages)


def test_parse_word_input_hyphen():
    term, translation = parse_word_input("word - translation")
    assert term == "word"
    assert translation == "translation"
