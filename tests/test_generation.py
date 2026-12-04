import hashlib
import os
import shutil
import struct
import subprocess
import unittest
import wave
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from gym_listening.application.generation import GenerationCancelled, SynthesisIdentity, generate
from gym_listening.domain.audio import pcm16
from gym_listening.domain.lesson import parse_lesson
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.media.renderer import FileMediaRenderer
from gym_listening.infrastructure.storage.pcm_cache import PcmCache


class FixtureEngine:
    def __init__(self):
        self.calls = 0

    def synthesize(self, text, voice, speed):
        self.calls += 1
        return [0.25] * 2400, 24000


class GenerationTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "Bài nghe"
        self.output = self.root / "output"
        self.cache = PcmCache(self.root / "cache")
        self.engine = FixtureEngine()
        self.identity = SynthesisIdentity("fixture-1", "model-A", "voices-A", "test-runtime")
        self.cancel = Event()
        self.media = FileMediaRenderer("absent-ffmpeg")
        self.events = []
        self.lesson = parse_lesson(dict(
            schema_version=1, lesson_id="W01-D01", mode="sample", target_minutes=[3, 5],
            voices={"A": "", "B": ""}, turns=[
                dict(scene="Intro", speaker="A", en=" Hi! ", vi=" Chào! ", pause=0.05),
                dict(scene="Intro", speaker="B", en="Yes.", vi="Vâng.", pause=0),
            ],
        ))

    def render(self, *formats):
        return generate(self.lesson, Settings(formats=formats, subtitle="VI"), self.output,
                        self.engine, self.identity, self.cache, self.media, self.cancel,
                        lambda percent, msg: self.events.append((percent, msg)))

    def test_pcm_validation_and_clipping(self):
        self.assertEqual(struct.unpack("<5h", pcm16([-2, -0.5, 0, 0.5, 2], 24000)),
                         (-32767, -16383, 0, 16383, 32767))
        for samples, rate in (([], 24000), ([0], 44100), ([[0]], 24000),
                              ([float("nan")], 24000), ([float("inf")], 24000)):
            with self.subTest(samples=samples, rate=rate), self.assertRaises(ValueError):
                pcm16(samples, rate)

    def test_timeline_progress_outputs_and_hits(self):
        with patch("gym_listening.application.generation.datetime") as clock:
            clock.now.return_value.strftime.return_value = "20261205_123456"
            first = self.render("wav", "srt", "txt")
            second = self.render("txt")
        self.assertEqual(first.directory.name, "20261205_123456_SAMPLE")
        self.assertEqual(second.directory.name, first.directory.name + "_1")
        self.assertEqual(first.duration_seconds, 0.25)
        self.assertEqual((first.cache_hits, second.cache_hits, self.engine.calls), (0, 2, 2))
        self.assertEqual([p for p, _ in self.events[:5]], [0, 42.5, 85, 90, 100])
        self.assertIn("outside target", self.events[4][1])
        self.assertEqual(len(list(first.directory.iterdir())), 6)
        self.assertEqual(len(list(second.directory.glob("*.txt"))), 2)
        with wave.open(str(next(first.directory.glob("*.wav")))) as audio:
            self.assertEqual(audio.getparams()[:4], (1, 2, 24000, 6000))
            audio.setpos(2400)
            self.assertEqual(audio.readframes(1200), bytes(2400))
        track = next(first.directory.glob("*Bilingual.srt")).read_text(encoding="utf-8")
        self.assertEqual(track, "1\n00:00:00,000 --> 00:00:00,100\nHi!\nChào!\n\n"
                         "2\n00:00:00,150 --> 00:00:00,250\nYes.\nVâng.\n")
        transcript = next(first.directory.glob("*Translation_VI.txt")).read_bytes()
        self.assertTrue(transcript.startswith(b"\xef\xbb\xbf"))
        self.assertIn("am_michael: Vâng.", transcript.decode("utf-8-sig"))

    def test_corrupt_entry_regeneration_and_identity_separation(self):
        self.render("txt")
        path = next(self.cache.directory.glob("*.pcm"))
        data = path.read_bytes()
        path.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        with self.assertLogs("gym_listening.infrastructure.storage.pcm_cache", level="WARNING"):
            self.assertEqual(self.render("txt").cache_hits, 1)
        self.assertEqual(path.read_bytes(), data)
        for field in ("engine_version", "model_fingerprint", "voices_fingerprint", "runtime_identity"):
            original = self.identity
            self.identity = replace(original, **{field: "changed"})
            self.assertEqual(self.render("txt").cache_hits, 0)
            self.identity = original

    def test_atomic_cache_failure_and_idle_clear(self):
        key = hashlib.sha256(b"example").hexdigest()
        self.cache.put(key, b"ab")
        with patch("gym_listening.infrastructure.storage.pcm_cache.os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                self.cache.put(key, b"cd")
        self.assertEqual(self.cache.get(key), b"ab")
        self.assertFalse(list(self.cache.directory.glob("*.part")))
        marker = self.cache.directory / "other.pcm"
        marker.touch()
        self.cache.clear()
        self.assertIsNone(self.cache.get(key))
        self.assertTrue(marker.exists())

    def test_encoder_failure_or_cancel_never_publishes(self):
        with self.assertRaises(FileNotFoundError):
            self.render("mp3")
        self.assertFalse(list((self.output / self.lesson.lesson_id).iterdir()))
        self.cache.clear()
        with patch.object(self.engine, "synthesize", side_effect=lambda *args:
                          (self.cancel.set() or [0.0], 24000)):
            with self.assertRaises(GenerationCancelled):
                self.render("txt")
        self.assertFalse(list((self.output / self.lesson.lesson_id).iterdir()))
        self.assertEqual(len(list(self.cache.directory.glob("*.pcm"))), 1)

    def test_real_ffmpeg_media(self):
        exe = os.environ.get("GYM_TEST_FFMPEG") or shutil.which("ffmpeg")
        if not exe:
            self.skipTest("Set GYM_TEST_FFMPEG to a local FFmpeg executable")
        self.media = FileMediaRenderer(exe)
        for formats in (("mp3", "mp4", "wav", "srt", "txt"), ("mp4",)):
            with self.subTest(formats=formats):
                result = self.render(*formats)
                base = result.directory / "W01-D01_Gym_SAMPLE"
                names = {p.name for p in result.directory.iterdir()}
                suffixes = [".mp4"]
                if "mp3" in formats:
                    suffixes += [".mp3", ".wav", "_EN.srt", "_VI.srt", "_Bilingual.srt",
                                 "_Transcript_EN.txt", "_Translation_VI.txt"]
                    subprocess.run([exe, "-v", "error", "-i", base.with_suffix(".mp3"),
                                    "-f", "null", "-"], check=True, capture_output=True)
                self.assertEqual(names, {base.name + suffix for suffix in suffixes})
                mp4 = base.with_suffix(".mp4")
                info = subprocess.run([exe, "-hide_banner", "-i", mp4], capture_output=True).stderr.decode(
                    errors="replace")
                self.assertIn("Video: h264", info)
                self.assertIn("Audio: aac", info)
                self.assertEqual(info.count("Subtitle: mov_text"), 3)
                self.assertRegex(info, r"\(vie\): Subtitle: mov_text[^\n]*\(default\)")
                for index, expected in enumerate(("Hi!", "Chào!", "Hi!\nChào!")):
                    data = subprocess.check_output([exe, "-v", "error", "-i", mp4, "-map",
                                                    f"0:s:{index}", "-f", "srt", "-"])
                    self.assertIn(expected, data.decode("utf-8").replace("\r\n", "\n"))
