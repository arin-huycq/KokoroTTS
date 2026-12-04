import json
import os
import subprocess
import time
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry
from gym_listening.infrastructure.hardware.selection import RuntimeSelection
from gym_listening.infrastructure.storage.lesson_json import load_lesson
from gym_listening.infrastructure.storage.preferences import Preferences, PreferencesStore


class SettingsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.store = PreferencesStore(root / "v4_data/config/config.json", root / "config.json")

    def test_migrate_and_restore_without_writing_v3(self):
        raw = '{"speaker1":"af_bella","formats":["wav"],"pause":0}'
        self.store.legacy.write_text(raw, encoding="utf-8-sig")
        original = self.store.legacy.read_bytes()
        prefs, notice = self.store.load()
        self.assertIn("Imported", notice)
        self.assertEqual((prefs.settings.speaker1, prefs.settings.formats, prefs.settings.pause),
                         ("af_bella", ("wav",), 0))
        self.assertFalse(self.store.path.exists())
        expected = Preferences(prefs.settings, CpuResources(1, 1, False), "auto")
        self.store.save(expected)
        self.assertEqual(self.store.load()[0], expected)
        self.assertEqual(self.store.legacy.read_bytes(), original)

    def test_malformed_recovery_and_failed_atomic_save(self):
        self.store.save(Preferences())
        original = self.store.path.read_bytes()
        with patch("gym_listening.infrastructure.storage.preferences.os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                self.store.save(Preferences(runtime="auto"))
        self.assertEqual(self.store.path.read_bytes(), original)
        self.assertEqual(list(self.store.path.parent.iterdir()), [self.store.path])
        for raw in ("{", "[]", '{"version":1,"settings":{"speed":false},"resources":{},"runtime":"cpu"}'):
            with self.subTest(raw=raw):
                self.store.path.write_text(raw, encoding="utf-8")
                prefs, notice = self.store.load()
                self.assertEqual(prefs, Preferences())
                self.assertIn("Using defaults", notice)
                self.assertEqual(self.store.path.read_text(), raw)

    def test_edge_requires_consent_even_after_migration(self):
        registry = Mock(spec=CpuRegistry)
        settings = Settings(engine="Edge TTS", speaker1="en-US-GuyNeural", speaker2="en-US-JennyNeural")
        events = list(RuntimeSelection(registry).events("cpu", settings=settings, preview_voice=settings.speaker1))
        self.assertEqual(events[-1]["type"], "failed")
        registry.start.assert_not_called()


@unittest.skipUnless(os.name == "nt" and os.getenv("GYM_TEST_DESKTOP") and os.getenv("GYM_TEST_ASSETS")
                     and os.getenv("GYM_TEST_CPU_PYTHON"),
                     "Set GYM_TEST_DESKTOP=1 to exercise Tk on a desktop")
class DesktopTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from gym_listening.presentation.desktop import Desktop

        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lessons = self.root / "lessons"
        self.lessons.mkdir()
        self.lesson = self.lessons / "example.json"
        self.lesson.write_text(json.dumps(dict(schema_version=1, lesson_id="W01-D01", mode="SAMPLE",
            voices={"A": "am_fenrir"}, turns=[dict(scene="Test", speaker="A", en="Ready.", vi="OK", pause=0)])))
        self.window = tk.Tk()
        self.window.withdraw()
        self.store = PreferencesStore(self.root / "v4_data/config/config.json", self.root / "config.json")
        self.store.save(Preferences(Settings(formats=("wav",))))
        self.registry = CpuRegistry(self.root, assets=Path(os.environ["GYM_TEST_ASSETS"]),
                                   python=Path(os.environ["GYM_TEST_CPU_PYTHON"]))
        self.ui = Desktop(self.window, self.lessons, self.store, lambda: RuntimeSelection(self.registry), load_lesson)
        self.addCleanup(self.ui.close)

    def wait_idle(self):
        deadline = time.monotonic() + 90
        ticks = 0
        while self.ui.active is not None and time.monotonic() < deadline:
            self.window.update()
            time.sleep(0.01)
            ticks += 1
        self.assertIsNone(self.ui.active, self.ui.status.get())
        return ticks

    def test_browse_refresh_save_and_invalid_input(self):
        self.assertEqual(self.ui.lesson_path(), self.lesson)
        external = self.root / "bài.json"
        external.write_text("{}", encoding="utf-8")
        with patch("gym_listening.presentation.desktop.filedialog.askopenfilename", return_value=str(external)):
            self.ui.browse()
        self.ui.refresh()
        self.assertEqual(self.ui.lesson_path(), external)
        self.ui.values["speed"].set("1.1")
        self.ui.save()
        self.assertEqual(self.store.load()[0].settings.speed, 1.1)
        self.ui.start("generate")
        self.wait_idle()
        self.assertIn("schema_version", self.ui.status.get())
        self.assertIsNone(self.ui.last_output)

    def test_edge_declined_and_explicit_gpu(self):
        self.ui.values["engine"].set("Edge TTS")
        self.ui.change_engine()
        with patch("gym_listening.presentation.desktop.messagebox.askyesno", return_value=False):
            self.ui.start("preview1")
        self.assertIsNone(self.ui.active)
        self.ui.values["runtime"].set("cuda")
        self.ui.start("probe")
        self.wait_idle()
        self.assertIn("CUDA", self.ui.status.get())
        self.assertFalse(self.registry.paths.output.exists())

    def test_worker_reports_missing_optional_edge(self):
        result = subprocess.run(
            [str(self.registry.python), "-I", "-B", "-c",
             "import importlib.util,sys;sys.exit(1 if importlib.util.find_spec('edge_tts') else 0)"])
        if result.returncode != 0:
            self.skipTest("Requires a CPU interpreter without optional Edge TTS")
        self.ui.values["engine"].set("Edge TTS")
        self.ui.change_engine()
        with patch("gym_listening.presentation.desktop.messagebox.askyesno", return_value=True):
            self.ui.start("preview1")
        self.wait_idle()
        self.assertIn("requires edge-tts", self.ui.status.get())
        self.assertIsNone(self.ui.preview_file)

    def test_real_generation_and_previews(self):
        with patch("winsound.PlaySound") as playback:
            for index in (1, 2):
                self.ui.start(f"preview{index}")
                original = self.ui.active
                self.ui.start("generate")
                self.assertIs(self.ui.active, original)
                self.assertEqual(str(self.ui.generate["state"]), "disabled")
                self.assertGreater(self.wait_idle(), 1)
                self.assertIsNotNone(self.ui.preview_file, self.ui.status.get())
                with wave.open(str(self.ui.preview_file), "rb") as wav:
                    self.assertEqual(wav.getparams()[:3], (1, 2, 24000))
                    self.assertGreater(wav.getnframes(), 0)
                self.assertTrue(playback.called)
            self.ui.start("generate")
            self.wait_idle()
            self.assertTrue(list(self.ui.last_output.glob("*.wav")))
            with patch("os.startfile") as opener:
                self.ui.open_output()
                opener.assert_called_once_with(self.ui.last_output)
            self.ui.start("generate")
            self.ui.cancel()
            self.wait_idle()
            self.assertIn("ancelled", self.ui.status.get())
            self.assertEqual(len(list(self.ui.last_output.parent.iterdir())), 1)

