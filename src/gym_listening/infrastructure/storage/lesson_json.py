"""Read a local UTF-8 lesson, including files saved with a BOM."""

import json
from pathlib import Path

from gym_listening.domain.lesson import Lesson, parse_lesson
from gym_listening.domain.validation import ValidationError


def load_lesson(path: Path) -> Lesson:
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as exc:
        raise ValidationError(f"{path.name} must contain UTF-8 text") from exc
    except json.JSONDecodeError as exc:
        raise ValidationError(f"{path.name}, line {exc.lineno}, column {exc.colno}: {exc.msg}") from exc
    return parse_lesson(raw)
