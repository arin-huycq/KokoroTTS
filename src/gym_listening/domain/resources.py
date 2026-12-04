"""CPU worker resource policy."""

import os
from dataclasses import dataclass, field


def cpu_count() -> int:
    return max(1, os.cpu_count() or 1)


@dataclass(frozen=True)
class CpuResources:
    inference_threads: int = field(default_factory=lambda: min(4, cpu_count()))
    ffmpeg_threads: int = field(default_factory=lambda: min(2, cpu_count()))
    below_normal: bool = True

    def __post_init__(self) -> None:
        for name in ("inference_threads", "ffmpeg_threads"):
            value = getattr(self, name)
            if type(value) is not int or not 1 <= value <= cpu_count():
                raise ValueError(f"{name} must be an integer between 1 and {cpu_count()}")
        if type(self.below_normal) is not bool:
            raise ValueError("below_normal must be a boolean")
