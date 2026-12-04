"""Immutable v1 lesson data and cross-field validation."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from .validation import ValidationError, number


@dataclass(frozen=True)
class Turn:
    scene: str
    speaker: str
    en: str
    vi: str
    speed: float
    pause: float | None


@dataclass(frozen=True)
class Lesson:
    schema_version: int
    lesson_id: str
    voices: Mapping[str, str]
    turns: tuple[Turn, ...]
    title: str | None
    mode: str | None
    target_minutes: tuple[float, float] | None


def parse_turn(raw: object, index: int, voices: Mapping[str, str]) -> Turn:
    field = f"turns[{index}]"
    if not isinstance(raw, dict):
        raise ValidationError(f"{field} must be an object")
    for key in ("scene", "speaker", "en", "vi"):
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            raise ValidationError(f"{field}.{key} must be nonblank text")
    if raw["speaker"] not in voices:
        raise ValidationError(f"{field}.speaker must match a role in voices")
    return Turn(
        raw["scene"], raw["speaker"], raw["en"], raw["vi"],
        number(raw.get("speed", 1), f"{field}.speed", 0.7, 1.3),
        number(raw["pause"], f"{field}.pause", 0, 15) if "pause" in raw else None,
    )


def parse_lesson(raw: object) -> Lesson:
    if not isinstance(raw, dict):
        raise ValidationError("lesson must be an object")
    version = raw.get("schema_version")
    if isinstance(version, bool) or version != 1:
        raise ValidationError("schema_version must equal 1")
    lesson_id = raw.get("lesson_id")
    if not isinstance(lesson_id, str) or not re.fullmatch(r"W[0-9]{2}-D[0-9]{2}", lesson_id):
        raise ValidationError("lesson_id must match Wxx-Dyy")
    voices = raw.get("voices")
    if not isinstance(voices, dict) or not voices or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in voices.items()
    ):
        raise ValidationError("voices must be a nonempty object mapping roles to strings")
    turns = raw.get("turns")
    if not isinstance(turns, list) or not turns:
        raise ValidationError("turns must be a nonempty array")
    for key in ("title", "mode"):
        if key in raw and not isinstance(raw[key], str):
            raise ValidationError(f"{key} must be text")
    target = None
    if "target_minutes" in raw:
        bounds = raw["target_minutes"]
        if not isinstance(bounds, list) or len(bounds) != 2:
            raise ValidationError("target_minutes must contain two numbers")
        minimum = number(bounds[0], "target_minutes[0]", 0)
        target = (minimum, number(bounds[1], "target_minutes[1]", minimum))
    return Lesson(
        1, lesson_id, MappingProxyType(dict(voices)),
        tuple(parse_turn(turn, i, voices) for i, turn in enumerate(turns)),
        raw.get("title"), raw.get("mode"), target,
    )
