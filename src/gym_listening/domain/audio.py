"""PCM and subtitle timing shared by the application and media adapters."""

import math
import sys
from array import array
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real

from .lesson import Turn


RATE = 24000


@dataclass(frozen=True)
class Cue:
    start: int
    end: int
    turn: Turn
    voice: str


def pcm16(samples: Sequence[float], rate: int) -> bytes:
    if rate != RATE or not len(samples) or getattr(samples, "ndim", 1) != 1:
        raise ValueError("Expected nonempty mono audio at 24000 Hz")
    values = array("f")
    for sample in samples:
        if not isinstance(sample, Real) or not math.isfinite(sample):
            raise ValueError("Expected finite mono samples")
        values.append(max(-1.0, min(1.0, float(sample))))
    # V3 scales in float32 before truncating to signed int16.
    for index, value in enumerate(values):
        values[index] = value * 32767
    pcm = array("h", map(int, values))
    if sys.byteorder != "little":
        pcm.byteswap()
    return pcm.tobytes()


def timestamp(frames: int) -> str:
    hours, rest = divmod(round(frames * 1000 / RATE), 3600000)
    minutes, rest = divmod(rest, 60000)
    seconds, ms = divmod(rest, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{ms:03}"
