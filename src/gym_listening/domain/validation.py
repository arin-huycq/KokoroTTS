"""Shared validation for numeric lesson and settings fields."""

import math


class ValidationError(ValueError):
    """Input failed validation at the field named in the message."""


def number(value: object, field: str, low: float, high: float = math.inf) -> float:
    if (type(value) not in (int, float) or not low <= value <= high
            or value == math.inf):
        raise ValidationError(f"{field} must be a finite number in [{low}, {high}]")
    try:
        return float(value)
    except OverflowError as exc:
        raise ValidationError(f"{field} exceeds the supported numeric range") from exc
