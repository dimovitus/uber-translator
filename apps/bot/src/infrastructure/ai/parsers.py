"""Response parsing helpers."""

import json
import re

from domain.entities import AIIdiomItem
from infrastructure.ai.errors import AIResponseParseError


def parse_lines(text: str, *, limit: int | None = None) -> list[str]:
    lines = [line.strip("-• ").strip() for line in text.splitlines() if line.strip()]
    if limit is not None:
        return lines[:limit]
    return lines


def parse_json_block(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise AIResponseParseError("Failed to parse AI JSON response") from exc

    if not isinstance(payload, dict):
        raise AIResponseParseError("AI JSON response must be an object")
    return payload


def parse_words_list(text: str) -> list[str]:
    payload = parse_json_block(text)
    words = payload.get("words", [])
    if not isinstance(words, list):
        raise AIResponseParseError("AI JSON response missing 'words' list")
    return [str(word).strip() for word in words if str(word).strip()]


def parse_examples_response(text: str, *, limit: int = 3) -> tuple[str | None, list[str]]:
    try:
        payload = parse_json_block(text)
        transcription_raw = payload.get("transcription")
        transcription = str(transcription_raw).strip() if transcription_raw else None
        examples_raw = payload.get("examples", [])
        if isinstance(examples_raw, list):
            examples = [str(item).strip() for item in examples_raw if str(item).strip()]
            if examples:
                return transcription, examples[:limit]
    except AIResponseParseError:
        pass

    return None, parse_lines(text, limit=limit)


def parse_idioms_list(text: str) -> list[AIIdiomItem]:
    payload = parse_json_block(text)
    idioms = payload.get("idioms", [])
    if not isinstance(idioms, list):
        raise AIResponseParseError("AI JSON response missing 'idioms' list")

    result: list[AIIdiomItem] = []
    for item in idioms:
        if not isinstance(item, dict):
            continue
        idiom = str(item.get("idiom", "")).strip()
        meaning = str(item.get("meaning", "")).strip()
        if idiom and meaning:
            result.append(AIIdiomItem(idiom=idiom, meaning=meaning))
    return result
