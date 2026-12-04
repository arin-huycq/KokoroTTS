"""One CPU job per subprocess. Requests and events use UTF-8 JSON Lines."""

import ctypes
import json
import os
import sys
import time
import wave
import msvcrt
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from gym_listening.application.generation import GenerationCancelled, check_cancel, generate
from gym_listening.domain.audio import RATE, pcm16
from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.media.renderer import FileMediaRenderer
from gym_listening.infrastructure.storage.lesson_json import load_lesson
from gym_listening.infrastructure.storage.paths import V4Paths
from gym_listening.infrastructure.storage.pcm_cache import PcmCache
from gym_listening.infrastructure.tts.cpu import CpuEngine


@contextmanager
def generation_slot(parent: Path):
    parent.mkdir(parents=True, exist_ok=True)
    with (parent / "worker.lock").open("a+b") as lock:
        lock.seek(0)
        try:
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError as exc:
            raise RuntimeError("Another CPU generation job owns this installation") from exc
        yield  # Closing the handle also releases the lock on errors and process exit.


def priority(below_normal: bool) -> str:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    process = ctypes.c_void_p(-1)
    value = 0x4000 if below_normal else 0x20
    if not kernel.SetPriorityClass(process, value) or kernel.GetPriorityClass(process) != value:
        raise ctypes.WinError(ctypes.get_last_error())
    return "below_normal" if below_normal else "normal"


class ParentPipe:
    """EOF on the parent control pipe requests cooperative cancellation."""

    def __init__(self):
        self.handle = ctypes.c_void_p(msvcrt.get_osfhandle(0))
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)

    def is_set(self) -> bool:
        available = ctypes.c_ulong()
        if self.kernel.PeekNamedPipe(self.handle, None, 0, None, ctypes.byref(available), None):
            return available.value != 0
        error = ctypes.get_last_error()
        if error in (109, 233):  # ERROR_BROKEN_PIPE / ERROR_PIPE_NOT_CONNECTED
            return True
        raise ctypes.WinError(error)


def run(request: dict, cancel: ParentPipe, emit) -> dict:
    resources = CpuResources(**request["resources"])
    paths = V4Paths.from_install_root(Path(request["root"]))
    assets = Path(request["assets"])
    if not assets.is_absolute():
        raise ValueError("Asset directory must be absolute")
    settings = Settings(**request["settings"])
    runtime = request.get("runtime", "cpu")
    edge = settings.engine == "Edge TTS"
    if edge and request.get("online") is not True:
        raise ValueError("Edge TTS requires online consent")
    emit("started", pid=os.getpid(), python=sys.executable, requested="edge-online" if edge else runtime, priority=priority(resources.below_normal),
         ffmpeg_threads=resources.ffmpeg_threads)
    check_cancel(cancel)
    if request["action"] == "probe" and not edge:
        with TemporaryDirectory() as folder:
            engine = CpuEngine(assets, resources, emit, Path(folder) / runtime, runtime)
            return engine.probe(cancel)
    action = request["action"]
    if action not in ("generate", "preview"):
        raise ValueError("Unknown worker action")
    lesson = load_lesson(Path(request["lesson"])) if action == "generate" else None
    with generation_slot(paths.cache.parent):
        emit("loading_model")
        if edge:
            from gym_listening.infrastructure.tts.edge import EdgeEngine
            engine = EdgeEngine(cancel, resources, emit)
        else:
            engine = CpuEngine(assets, resources, emit, None, runtime)
        check_cancel(cancel)
        if action == "preview":
            voice = request["preview_voice"]
            if voice not in (settings.speaker1, settings.speaker2):
                raise ValueError("Select a configured preview voice")
            text = "Hey, got a minute? I just wanted to check how things are going with the new feature."
            samples, rate = engine.synthesize(text, voice, settings.speed)
            pcm = pcm16(samples, rate)
            check_cancel(cancel)
            paths.cache.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=paths.cache, prefix="preview-", suffix=".wav", delete=False) as tmp:
                path = Path(tmp.name)
            try:
                with wave.open(str(path), "wb") as out:
                    out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                    out.writeframes(pcm)
                check_cancel(cancel)
                return dict(preview=str(path), voice=voice, seconds=len(pcm) / (2 * RATE))
            except BaseException:
                path.unlink(missing_ok=True)
                raise
        ffmpeg = "ffmpeg"
        if {"mp3", "mp4"}.intersection(settings.formats):
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        media = FileMediaRenderer(ffmpeg, threads=resources.ffmpeg_threads,
                                  on_started=lambda pid: emit("encoding", pid=pid))
        result = generate(lesson, settings, paths.output, engine, engine.identity,
                          PcmCache(paths.cache), media, cancel,
                          lambda pct, msg: emit("progress", percent=pct, message=msg))
        return dict(directory=str(result.directory), seconds=result.duration_seconds,
                    cache_hits=result.cache_hits)


def main() -> int:
    # Keep native/library stdout out of the structured event stream.
    with os.fdopen(os.dup(1), "w", encoding="utf-8") as events:
        os.dup2(2, 1)

        def emit(kind: str, **fields) -> None:
            print(json.dumps(dict(type=kind, clock=time.perf_counter(), **fields)), file=events, flush=True)

        cancel = ParentPipe()
        try:
            request = json.loads(sys.stdin.buffer.readline())

            result = run(request, cancel, emit)
            emit("completed", **result)
            return 0
        except GenerationCancelled:
            emit("cancelled")
            return 2
        except Exception as exc:
            emit("failed", message=str(exc), error=type(exc).__name__)
            return 1


if __name__ == "__main__":
    raise SystemExit(main())
