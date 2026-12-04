import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from gym_listening.domain.lesson import parse_lesson
from gym_listening.domain.validation import ValidationError
from gym_listening.infrastructure.storage.lesson_json import load_lesson


ROOT = Path(__file__).resolve().parents[1]


def sample():
    return dict(schema_version=1, lesson_id="W01-D01", voices={"A": "am_fenrir"},
                turns=[dict(scene="Intro", speaker="A", en="Hi!", vi="Chào!")])


class LessonTests(unittest.TestCase):
    def test_both_repository_samples(self):
        for name in ("W01-D01", "W01-D02"):
            with self.subTest(name=name):
                path = ROOT / "lessons" / f"{name}_SAMPLE.json"
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
                lesson = load_lesson(path)
                self.assertEqual(lesson.lesson_id, name)
                self.assertEqual(list(lesson.voices.items()), list(raw["voices"].items()))
                self.assertEqual([t.en for t in lesson.turns], [t["en"] for t in raw["turns"]])
                self.assertEqual([t.vi for t in lesson.turns], [t["vi"] for t in raw["turns"]])

    def test_utf8_bom_and_decode_errors(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "Bài nghe.json"
            path.write_text(json.dumps(sample(), ensure_ascii=False), encoding="utf-8-sig")
            self.assertEqual(load_lesson(path).turns[0].vi, "Chào!")
            path.write_bytes(b"{")
            with self.assertRaisesRegex(ValidationError, "line 1"):
                load_lesson(path)
            path.write_bytes(b"\xff")
            with self.assertRaisesRegex(ValidationError, "UTF-8"):
                load_lesson(path)

    def test_invalid_lesson_fields(self):
        cases = {
            "schema_version": (True, 2, "1"), "lesson_id": ("W1-D01", "W０１-D01", None),
            "voices": ({}, [], {"A": 1}), "turns": ([], {}, None),
            "mode": (None, False), "title": (123,),
            "target_minutes": ([2, 1], [-1, 2], [True, 2], [0, float("inf")],
                               [float("nan"), 1], [1], None),
        }
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    with self.assertRaisesRegex(ValidationError, field):
                        parse_lesson({**sample(), field: value})

    def test_invalid_turn_fields(self):
        cases = {"speaker": ("B", "", [], None), "scene": (" ",), "en": ("",), "vi": (None,),
                 "speed": (True, 0.69, 1.31, float("nan"), None),
                 "pause": (False, -0.1, 15.1, float("inf"), None)}
        for field, values in cases.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    raw = sample()
                    raw["turns"][0][field] = value
                    with self.assertRaisesRegex(ValidationError, r"turns\[0\]\." + field):
                        parse_lesson(raw)
