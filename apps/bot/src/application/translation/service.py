"""Translation use cases."""

import hashlib
import json
import time

from domain.entities import TranslationResult
from domain.ports import ICache, ITranslationProvider
from shared.defaults import TRANSLATION_CACHE_MAX_ENTRIES
from shared.lang import normalize_lang


class TranslationService:
    def __init__(
        self,
        translator: ITranslationProvider,
        *,
        cache: ICache | None = None,
        cache_ttl_sec: int = 86400,
        max_cache_entries: int = TRANSLATION_CACHE_MAX_ENTRIES,
    ) -> None:
        self._translator = translator
        self._cache = cache
        self._cache_ttl_sec = cache_ttl_sec
        self._max_cache_entries = max_cache_entries
        self._local_cache: dict[str, tuple[TranslationResult, float]] = {}

    async def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        return await self._translator.translate(text, source_lang, target_lang)

    async def translate_with_cache(
        self,
        text: str,
        source_lang: str,
        target_lang: str,
    ) -> TranslationResult:
        cache_key = self._cache_key(text, source_lang, target_lang)
        cached = await self._get_cached(cache_key)
        if cached is not None:
            return cached

        result = await self._translator.translate(text, source_lang, target_lang)
        await self._set_cached(cache_key, result)
        return result

    def _cache_key(self, text: str, source_lang: str, target_lang: str) -> str:
        payload = {
            "text": text.strip(),
            "source": normalize_lang(source_lang),
            "target": normalize_lang(target_lang),
            "provider": getattr(self._translator, "name", "unknown"),
        }
        raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    async def _get_cached(self, key: str) -> TranslationResult | None:
        if self._cache is not None:
            raw = await self._cache.get(key)
            if raw is not None:
                return self._deserialize_result(raw)

        entry = self._local_cache.get(key)
        if entry is None:
            return None

        result, expires_at = entry
        if time.monotonic() > expires_at:
            self._local_cache.pop(key, None)
            return None
        return result

    async def _set_cached(self, key: str, result: TranslationResult) -> None:
        if self._cache is not None:
            await self._cache.set(key, self._serialize_result(result), ttl_sec=self._cache_ttl_sec)

        self._evict_expired()
        if len(self._local_cache) >= self._max_cache_entries:
            oldest_key = min(self._local_cache, key=lambda item: self._local_cache[item][1])
            self._local_cache.pop(oldest_key, None)
        self._local_cache[key] = (result, time.monotonic() + self._cache_ttl_sec)

    def _evict_expired(self) -> None:
        now = time.monotonic()
        expired = [key for key, (_, expires_at) in self._local_cache.items() if now > expires_at]
        for key in expired:
            self._local_cache.pop(key, None)

    def clear_cache(self) -> None:
        self._local_cache.clear()

    @staticmethod
    def _serialize_result(result: TranslationResult) -> str:
        return json.dumps(
            {
                "term": result.term,
                "translation": result.translation,
                "source_lang": result.source_lang,
                "target_lang": result.target_lang,
                "provider": result.provider,
                "detected_language": result.detected_language,
            },
            ensure_ascii=False,
        )

    @staticmethod
    def _deserialize_result(raw: str) -> TranslationResult:
        data = json.loads(raw)
        return TranslationResult(
            term=data["term"],
            translation=data["translation"],
            source_lang=data["source_lang"],
            target_lang=data["target_lang"],
            provider=data["provider"],
            detected_language=data.get("detected_language"),
        )
