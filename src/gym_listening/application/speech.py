"""Prepare speech inputs from validated lesson data and preferences."""

from dataclasses import dataclass

from gym_listening.domain.lesson import Lesson, Turn
from gym_listening.domain.settings import VOICES, Settings


@dataclass(frozen=True)
class SpeechRequest:
    text: str
    voice: str
    speed: float
    pause: float


def resolve_voices(lesson: Lesson, settings: Settings) -> dict[str, str]:
    overrides = (settings.speaker1, settings.speaker2)
    result = {}
    for index, (role, configured) in enumerate(lesson.voices.items()):
        if index < len(overrides):
            result[role] = overrides[index]
        else:
            result[role] = configured if configured in VOICES[settings.engine] else settings.speaker2
    return result


def prepare_turn(turn: Turn, voice: str, settings: Settings) -> SpeechRequest:
    return SpeechRequest(
        " ".join(turn.en.split()), voice,
        round(max(0.7, min(1.3, turn.speed * settings.speed)), 3),
        settings.pause if turn.pause is None else turn.pause,
    )
