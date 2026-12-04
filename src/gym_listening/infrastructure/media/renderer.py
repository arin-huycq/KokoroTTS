"""Local FFmpeg encoder and V3-compatible text outputs."""

import subprocess
import wave
from pathlib import Path
from tempfile import TemporaryFile

from gym_listening.application.generation import check_cancel
from gym_listening.application.ports import Cancellation, EncodeRequest

from .text_tracks import TRACKS, subtitles, transcripts


class FileMediaRenderer:
    def __init__(self, ffmpeg: str | Path = "ffmpeg", *, threads: int = 2, on_started=None):
        if type(threads) is not int or threads < 1:
            raise ValueError("FFmpeg threads must be positive")
        self.threads = str(threads)
        self.on_started = on_started
        self.ffmpeg = str(ffmpeg)

    def _run(self, args: list, cancel: Cancellation) -> None:
        check_cancel(cancel)
        bounded = []
        for arg in args[:-1]:
            if arg == "-i":
                bounded.extend(["-threads", self.threads])
            bounded.append(arg)
        bounded.extend(["-threads", self.threads, args[-1]])
        with TemporaryFile() as errors, subprocess.Popen(
            [self.ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-filter_threads", self.threads,
             "-filter_complex_threads", self.threads, *map(str, bounded)],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ) as process:
            try:
                if self.on_started is not None:
                    self.on_started(process.pid)
                while process.poll() is None:
                    check_cancel(cancel)
                    try:
                        process.wait(timeout=0.15)
                    except subprocess.TimeoutExpired:
                        continue
                if process.returncode:
                    errors.seek(max(0, errors.tell() - 3000))
                    raise RuntimeError("FFmpeg failed: " + errors.read().decode(errors="replace"))
            finally:
                if process.poll() is None:
                    try:
                        process.communicate(input=b"q\n", timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=5)

    def decode_mono(self, source: Path, output: Path, cancel: Cancellation) -> None:
        self._run(["-i", source, "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", output], cancel)

    def encode(self, request: EncodeRequest, cancel: Cancellation) -> None:
        folder, base, wav = request.output_dir, request.base_name, request.wav
        formats = request.settings.formats
        check_cancel(cancel)
        if "txt" in formats:
            transcripts(folder, base, request.cues)
        if "srt" in formats or "mp4" in formats:
            tracks = subtitles(folder if "srt" in formats else wav.parent, base, request.cues)
        if "mp3" in formats:
            self._run(["-i", wav, "-c:a", "libmp3lame", "-b:a", "96k", folder / (base + ".mp3")], cancel)
        if "mp4" in formats:
            with wave.open(str(wav), "rb") as audio:
                duration = audio.getnframes() / audio.getframerate()
            args = ["-f", "lavfi", "-i", f"color=c=0x101827:s=1280x720:r=10:d={duration:.6f}",
                    "-i", wav]
            for track in tracks:
                args.extend(["-i", track])
            args.extend(["-map", "0:v:0", "-map", "1:a:0", "-map", "2:s:0", "-map", "3:s:0",
                         "-map", "4:s:0", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
                         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-c:s", "mov_text"])
            for idx, (choice, lang, caption) in enumerate(TRACKS):
                args.extend([f"-metadata:s:s:{idx}", f"language={lang}",
                             f"-metadata:s:s:{idx}", f"handler_name={caption}",
                             f"-disposition:s:{idx}", "default" if request.settings.subtitle == choice else "0"])
            self._run(args + ["-movflags", "+faststart", folder / (base + ".mp4")], cancel)
