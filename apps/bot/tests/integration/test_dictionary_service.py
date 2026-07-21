"""Integration tests for DictionaryService."""

import pytest

from domain.errors import DuplicateWordError, WordNotFoundError


@pytest.mark.asyncio
async def test_add_and_get_word(dictionary_service):
    service, user = dictionary_service

    entry = await service.add_word(user.id, "hello", tags=["basics", "greeting"])
    assert entry.term == "hello"
    assert entry.translation == "[ru]hello"
    assert "basics" in entry.tags
    assert "greeting" in entry.tags

    loaded = await service.get_word(user.id, entry.id)
    assert loaded.id == entry.id
    assert loaded.deck_name == "Мой словарь"


@pytest.mark.asyncio
async def test_duplicate_word_raises(dictionary_service):
    service, user = dictionary_service
    await service.add_word(user.id, "world")
    with pytest.raises(DuplicateWordError):
        await service.add_word(user.id, "world")


@pytest.mark.asyncio
async def test_list_search_and_delete(dictionary_service):
    service, user = dictionary_service

    await service.add_word(user.id, "apple", translation="яблоко", tags=["food"])
    entry2 = await service.add_word(user.id, "banana", translation="банан", tags=["food"])

    all_words = await service.list_words(user.id)
    assert len(all_words) == 2

    by_tag = await service.list_words(user.id, tag="food")
    assert len(by_tag) == 2

    found = await service.search(user.id, "бан")
    assert len(found) == 1
    assert found[0].term == "banana"

    await service.delete_word(user.id, entry2.id)
    with pytest.raises(WordNotFoundError):
        await service.get_word(user.id, entry2.id)


@pytest.mark.asyncio
async def test_delete_word_by_term(dictionary_service):
    service, user = dictionary_service

    entry = await service.add_word(user.id, "remove-me", translation="удалить")
    deleted = await service.delete_word_by_term(user.id, "remove-me")

    assert deleted.id == entry.id
    with pytest.raises(WordNotFoundError):
        await service.get_word(user.id, entry.id)


@pytest.mark.asyncio
async def test_delete_word_by_term_not_found(dictionary_service):
    service, user = dictionary_service

    with pytest.raises(WordNotFoundError):
        await service.delete_word_by_term(user.id, "missing-word")


@pytest.mark.asyncio
async def test_add_word_auto_translates_by_detected_language(dictionary_service):
    service, user = dictionary_service

    english = await service.add_word(user.id, "hello")
    assert english.term == "hello"
    assert english.translation == "[ru]hello"

    russian = await service.add_word(user.id, "привет")
    assert russian.term == "greeting"
    assert russian.translation == "привет"


@pytest.mark.asyncio
async def test_tag_management(dictionary_service):
    service, user = dictionary_service
    entry = await service.add_word(user.id, "cat", translation="кот", tags=["animals"])

    updated = await service.add_tags(user.id, entry.id, ["pets"])
    assert "pets" in updated.tags
    assert "animals" in updated.tags

    trimmed = await service.remove_tags(user.id, entry.id, ["animals"])
    assert "animals" not in trimmed.tags
    assert "pets" in trimmed.tags

    tags = await service.list_tags(user.id)
    assert len(tags) >= 2
