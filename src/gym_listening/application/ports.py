"""Boundaries for application services. Concrete adapters belong to infrastructure."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from gym_listening.domain.audio import Cue
from gym_listening.domain.settings import Settings


class TtsEngine(Protocol):
    def synthesize(self, text: str, voice: str, speed: float) -> tuple[Sequence[float], int]: ...


class Cache(Protocol):
    """Cache validated mono PCM frames as little-endian signed 16-bit bytes."""

    def get(self, key: str) -> bytes | None: ...
    def put(self, key: str, pcm: bytes) -> None: ...


class SettingsStore(Protocol):
    def load(self) -> Settings: ...
    def save(self, settings: Settings) -> None: ...


@dataclass(frozen=True)
class ProbeResult:
    available: bool
    actual_providers: tuple[str, ...]
    reason: str
    adapter_evidence: str | None


class RuntimeRegistry(Protocol):
    def probe(self, profile: str) -> ProbeResult: ...


class Cancellation(Protocol):
    def is_set(self) -> bool: ...


@dataclass(frozen=True)
class EncodeRequest:
    wav: Path
    output_dir: Path
    base_name: str
    settings: Settings
    cues: tuple[Cue, ...] = ()


class MediaRenderer(Protocol):
    def encode(self, request: EncodeRequest, cancel: Cancellation) -> None: ...
