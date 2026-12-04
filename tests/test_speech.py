import json
import unittest
from pathlib import Path

from gym_listening.application.ports import TtsEngine
from gym_listening.application.speech import prepare_turn, resolve_voices
from gym_listening.domain.lesson import Turn, parse_lesson
from gym_listening.domain.settings import Settings
from gym_listening.domain.validation import ValidationError


class SpeechTests(unittest.TestCase):
    def test_v3_default_settings(self):
        path = Path(__file__).resolve().parents[1] / "config_V3_default.json"
        self.assertEqual(Settings(**json.loads(path.read_text(encoding="utf-8-sig"))), Settings())

    def test_invalid_settings(self):
        for field, value in (("formats", []), ("formats", ["avi"]), ("subtitle", "yes"),
                             ("pause", False), ("speed", 1.3), ("speaker1", "missing"),
                             ("engine", "unknown")):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(ValidationError, field):
                    Settings(**{field: value})

    def test_role_order_and_engine_specific_voices(self):
        raw = dict(schema_version=1, lesson_id="W01-D01",
                   voices={"Z": "", "A": "", "B": "af_bella", "C": "en-US-AriaNeural"},
                   turns=[dict(scene="Intro", speaker="Z", en="Hi", vi="Chào")])
        lesson = parse_lesson(raw)
        for settings, expected in (
            (Settings(), ["am_fenrir", "am_michael", "af_bella", "am_michael"]),
            (Settings(engine="Edge TTS", speaker1="en-US-JennyNeural", speaker2="en-US-GuyNeural"),
             ["en-US-JennyNeural", "en-US-GuyNeural", "en-US-GuyNeural", "en-US-AriaNeural"]),
        ):
            self.assertEqual(list(resolve_voices(lesson, settings).items()),
                             list(zip(raw["voices"], expected, strict=True)))

    def test_speed_pause_and_whitespace(self):
        for speed, multiplier, pause, expected_speed, expected_pause in (
            (1.3, 1.2, 0, 1.3, 0), (0.7, 0.8, 15, 0.7, 15),
            (1.111, 1.111, None, 1.234, 0.9),
        ):
            turn = Turn("Intro", "A", "  It's\n fine! ", "Ổn!", speed, pause)
            request = prepare_turn(turn, "af_bella", Settings(speed=multiplier, pause=0.9))
            self.assertEqual((request.text, request.voice, request.speed, request.pause),
                             ("It's fine!", "af_bella", expected_speed, expected_pause))

    def test_fake_tts_port_accepts_prepared_input(self):
        calls = []

        class FakeEngine:
            def synthesize(self, text, voice, speed):
                calls.append((text, voice, speed))
                return (), 24000

        engine: TtsEngine = FakeEngine()
        request = prepare_turn(Turn("S", "A", " Hi! ", "Chào!", 1, None), "af_heart", Settings())
        engine.synthesize(request.text, request.voice, request.speed)
        self.assertEqual(calls, [("Hi!", "af_heart", 1.0)])
