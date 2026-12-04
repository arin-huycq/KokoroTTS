"""Validated rendering preferences using V3 defaults."""

from dataclasses import dataclass
from types import MappingProxyType

from .validation import ValidationError, number


VOICES = MappingProxyType({
    "Kokoro ONNX": ("am_fenrir", "am_michael", "af_heart", "af_bella"),
    "Edge TTS": ("en-US-GuyNeural", "en-US-ChristopherNeural",
                 "en-US-JennyNeural", "en-US-AriaNeural"),
})


@dataclass(frozen=True)
class Settings:
    engine: str = "Kokoro ONNX"
    speaker1: str = "am_fenrir"
    speaker2: str = "am_michael"
    speed: float = 1.0
    pause: float = 0.45
    subtitle: str = "Off"
    formats: tuple[str, ...] = ("mp3", "mp4", "srt", "txt")

    def __post_init__(self) -> None:
        if not isinstance(self.engine, str) or self.engine not in VOICES:
            raise ValidationError("engine must identify a supported TTS engine")
        for field in ("speaker1", "speaker2"):
            if getattr(self, field) not in VOICES[self.engine]:
                raise ValidationError(f"{field} must be a voice for {self.engine}")
        number(self.speed, "speed", 0.8, 1.2)
        number(self.pause, "pause", 0, 15)
        if self.subtitle not in ("Off", "EN", "VI", "Bilingual"):
            raise ValidationError("subtitle must be Off, EN, VI or Bilingual")
        if not isinstance(self.formats, (list, tuple)) or not self.formats or any(
            fmt not in ("mp3", "mp4", "srt", "txt", "wav") for fmt in self.formats
        ):
            raise ValidationError("formats must select one or more supported outputs")
        object.__setattr__(self, "formats", tuple(self.formats))
