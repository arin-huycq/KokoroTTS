"""Turn-by-turn generation into a staged, atomically published lesson directory."""

import hashlib
import json
import logging
import re
import wave
from collections.abc import Callable
from dataclasses import astuple, dataclass
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

from gym_listening.domain.audio import RATE, Cue, pcm16
from gym_listening.domain.lesson import Lesson
from gym_listening.domain.settings import Settings

from .ports import Cache, Cancellation, EncodeRequest, MediaRenderer, TtsEngine
from .speech import prepare_turn, resolve_voices


LOG = logging.getLogger(__name__)


@dataclass(frozen=True)
class SynthesisIdentity:
    engine_version: str
    model_fingerprint: str
    voices_fingerprint: str
    runtime_identity: str


class GenerationCancelled(RuntimeError):
    pass


def check_cancel(cancel: Cancellation) -> None:
    if cancel.is_set():
        raise GenerationCancelled("Generation cancelled")


@dataclass(frozen=True)
class GenerationResult:
    directory: Path
    duration_seconds: float
    cache_hits: int


def publish(staged: Path, parent: Path, mode: str) -> Path:
    stem = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + mode
    index = 0
    while True:
        dest = parent / (stem if index == 0 else f"{stem}_{index}")
        if not dest.exists():
            try:
                return staged.rename(dest)
            except OSError:
                if not dest.exists():
                    raise
        index += 1


def generate(lesson: Lesson, settings: Settings, output: Path, engine: TtsEngine,
             identity: SynthesisIdentity, cache: Cache, media: MediaRenderer,
             cancel: Cancellation, progress: Callable[[float, str], None]) -> GenerationResult:
    check_cancel(cancel)
    if not re.fullmatch(r"W[0-9]{2}-D[0-9]{2}", lesson.lesson_id):
        raise ValueError("Invalid lesson_id for output directory")
    parent = output / lesson.lesson_id
    parent.mkdir(parents=True, exist_ok=True)
    mode = "SAMPLE" if "sample" in (lesson.mode or "").lower() else "FULL"
    base = f"{lesson.lesson_id}_Gym_{mode}"
    voices = resolve_voices(lesson, settings)
    cursor = hits = 0
    cues = []
    progress(0, "Preparing lesson")
    with TemporaryDirectory(prefix=".render_", dir=parent) as tmp:
        work = Path(tmp)
        staged = work / "output"
        staged.mkdir()
        wav = work / (base + ".wav")
        with wave.open(str(wav), "wb") as writer:
            writer.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            for index, turn in enumerate(lesson.turns, 1):
                check_cancel(cancel)
                request = prepare_turn(turn, voices[turn.speaker], settings)
                fields = ("pcm-v1", settings.engine, *astuple(identity), RATE,
                          request.text, request.voice, request.speed)
                key = hashlib.sha256(json.dumps(fields, ensure_ascii=False).encode()).hexdigest()
                pcm = cache.get(key)
                hit = pcm is not None
                if pcm is None:
                    samples, rate = engine.synthesize(request.text, request.voice, request.speed)
                    try:
                        pcm = pcm16(samples, rate)
                    except ValueError as exc:
                        raise ValueError(f"Invalid audio at turn {index}: {exc}") from exc
                    cache.put(key, pcm)
                hits += int(hit)
                state = "hit" if hit else "miss"
                LOG.info("Turn %d cache %s", index, state)
                end = cursor + len(pcm) // 2
                cues.append(Cue(cursor, end, turn, request.voice))
                writer.writeframesraw(pcm)
                gap = round(request.pause * RATE)
                writer.writeframesraw(bytes(2 * gap))
                cursor = end + gap
                progress(85 * index / len(lesson.turns), f"Turn {index}/{len(lesson.turns)}: cache {state}")
        check_cancel(cancel)
        progress(90, "Writing selected formats")
        media.encode(EncodeRequest(wav, staged, base, settings, tuple(cues)), cancel)
        if "wav" in settings.formats:
            wav.rename(staged / wav.name)
        check_cancel(cancel)
        dest = publish(staged, parent, mode)
    duration = cursor / RATE
    message = f"Done: {duration / 60:.2f} min"
    if lesson.target_minutes and not lesson.target_minutes[0] <= duration / 60 <= lesson.target_minutes[1]:
        message += f" (outside target {lesson.target_minutes} min)"
    progress(100, message)
    return GenerationResult(dest, duration, hits)
