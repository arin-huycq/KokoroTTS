"""Opt-in Edge speech adapter for workers with the optional dependency installed."""

import asyncio
import wave
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from tempfile import TemporaryDirectory

from gym_listening.application.generation import SynthesisIdentity, check_cancel
from gym_listening.domain.audio import RATE
from gym_listening.infrastructure.media.renderer import FileMediaRenderer


class EdgeEngine:
    def __init__(self, cancel, resources, emit):
        try:
            import edge_tts
            import imageio_ffmpeg
            engine_version = version("edge-tts")
        except (ImportError, PackageNotFoundError) as exc:
            raise RuntimeError("Edge TTS requires edge-tts and imageio-ffmpeg in the selected "
                               "worker environment. Select Kokoro for offline speech.") from exc
        self.client = edge_tts
        self.cancel = cancel
        self.emit = emit
        self.decoder = FileMediaRenderer(imageio_ffmpeg.get_ffmpeg_exe(), threads=resources.ffmpeg_threads)
        self.identity = SynthesisIdentity(engine_version, "Edge online service", "Edge online voices",
                                         "edge-online")

    async def download(self, text, voice, speed, path):
        task = asyncio.create_task(self.client.Communicate(
            text, voice, rate=f"{round((speed - 1) * 100):+d}%").save(str(path)))
        try:
            while not task.done():
                check_cancel(self.cancel)
                await asyncio.wait([task], timeout=0.15)
            await task
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)

    def synthesize(self, text, voice, speed):
        import array
        import sys

        check_cancel(self.cancel)
        self.emit("synthesizing", voice=voice)
        with TemporaryDirectory() as folder:
            mp3 = Path(folder) / "speech.mp3"
            wav = Path(folder) / "speech.wav"
            asyncio.run(self.download(text, voice, speed, mp3))
            self.decoder.decode_mono(mp3, wav, self.cancel)
            with wave.open(str(wav)) as audio:
                samples = array.array("h")
                samples.frombytes(audio.readframes(audio.getnframes()))
            if sys.byteorder != "little":
                samples.byteswap()
            return [n / 32768 for n in samples], RATE
