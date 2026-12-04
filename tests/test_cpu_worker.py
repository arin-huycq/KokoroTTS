"""Real CPU tests opt in through existing local packages and assets."""

import ctypes
import json
import os
import subprocess
import unittest
import wave
from pathlib import Path
from tempfile import TemporaryDirectory

from gym_listening.domain.resources import CpuResources, cpu_count
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry


class CpuPolicyTests(unittest.TestCase):
    def test_thread_validation(self):
        for value in (True, 0, -1, cpu_count() + 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                CpuResources(inference_threads=value)
        self.assertLessEqual(CpuResources().inference_threads, 4)

    def test_missing_cpu_environment_is_reported(self):
        with TemporaryDirectory() as temp:
            registry = CpuRegistry(Path(temp))
            self.assertFalse(registry.probe("cuda").available)
            result = registry.probe("cpu")
            self.assertFalse(result.available)
            self.assertIn(".venv_v4_cpu", result.reason)


@unittest.skipUnless(os.name == "nt" and os.getenv("GYM_TEST_CPU_PYTHON")
                     and os.getenv("GYM_TEST_ASSETS"), "Requires explicit local CPU runtime and assets")
class RealCpuTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.python = Path(os.environ["GYM_TEST_CPU_PYTHON"])
        self.assets = Path(os.environ["GYM_TEST_ASSETS"])
        self.registry = CpuRegistry(self.root, assets=self.assets, python=self.python)
        self.lesson = self.root / "fixture.json"
        self.lesson.write_text(json.dumps(dict(schema_version=1, lesson_id="W01-D01", mode="SAMPLE",
            voices={"A": "", "B": ""}, turns=[
                dict(scene="Test", speaker="A", en="Good morning.", vi="Chào.", pause=0.1),
                dict(scene="Test", speaker="B", en="Ready to start.", vi="Sẵn sàng.", pause=0)
            ])), encoding="utf-8")
        self.settings = Settings(formats=("wav", "srt", "txt"))

    def test_concurrent_generation_and_cancelled_probe(self):
        from gym_listening.infrastructure.worker.cpu import generation_slot
        with generation_slot(self.registry.paths.cache.parent):
            second = list(self.registry.start(lesson=self.lesson, settings=self.settings).events())
            self.assertEqual(second[-1]["type"], "failed")
            self.assertIn("Another CPU generation", second[-1]["message"])
        probe = self.registry.start()
        for event in probe.events():
            if event["type"] == "synthesizing":
                probe.cancel()
        self.assertEqual(event["type"], "cancelled", event)

    def test_real_probe(self):
        self.assertTrue(self.registry.probe("cpu").available, self.registry.last_probe)
        self.assertEqual(set(self.registry.last_probe["voice_frames"]), {"am_fenrir", "am_michael"})
        self.assertGreater(self.registry.last_probe["node_executions"]["CPUExecutionProvider"], 0)

    def test_cancel_synthesis_and_encoder_then_reuse(self):
        for phase, settings in (("synthesizing", self.settings), ("encoding", Settings(formats=("mp4",)))):
            job = self.registry.start(lesson=self.lesson, settings=settings)
            handle = None
            observed = False
            for event in job.events():
                if event["type"] == phase and not observed:
                    observed = True
                    if phase == "encoding":
                        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
                        kernel.OpenProcess.restype = ctypes.c_void_p
                        handle = kernel.OpenProcess(0x100000, False, event["pid"])
                        self.assertTrue(handle)
                        self.addCleanup(kernel.CloseHandle, ctypes.c_void_p(handle))
                    job.cancel()
            self.assertTrue(observed)
            self.assertEqual(event["type"], "cancelled", event)
            self.assertEqual(job.process.returncode, 2)
            self.assertFalse(list((self.registry.paths.output / "W01-D01").iterdir()))
            if handle:
                self.assertEqual(kernel.WaitForSingleObject(ctypes.c_void_p(handle), 1000), 0)
        events = list(self.registry.start(lesson=self.lesson, settings=self.settings).events())
        self.assertEqual(events[-1]["type"], "completed", events[-1])
        self.assertEqual(events[-1]["cache_hits"], 2)

    def test_v3_parity(self):
        events = list(self.registry.start(lesson=self.lesson, settings=self.settings).events())
        self.assertEqual(events[-1]["type"], "completed", events[-1])
        actual = Path(events[-1]["directory"])
        # Instantiate the original V3 provider against its assets, then redirect
        # every V3 cache/output write into the temporary fixture directory.
        reference = """
import sys, threading
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import Gym_Listening_V3 as v3
v3.ROOT = Path(sys.argv[2])
cancel = threading.Event()
engine = v3.Provider('Kokoro ONNX', cancel)
v3.ROOT = Path(sys.argv[3])
cfg = dict(v3.DEFAULT, formats=['wav', 'srt', 'txt'])
v3.render(v3.load_lesson(sys.argv[4]), cfg, v3.ROOT/'reference', cancel,
          lambda *args: None, lambda *args: engine)
"""
        subprocess.run([self.python, "-I", "-B", "-c", reference,
                        Path(__file__).resolve().parents[1], self.assets, self.root, self.lesson],
                       check=True, timeout=120, cwd=self.root)
        expected, = (self.root / "reference").iterdir()
        self.assertEqual({f.name for f in actual.iterdir()}, {f.name for f in expected.iterdir()})
        for path in expected.iterdir():
            other = actual / path.name
            if path.suffix == ".wav":
                with wave.open(str(path)) as left, wave.open(str(other)) as right:
                    self.assertEqual(left.getparams(), right.getparams())
                    self.assertGreater(left.getnframes(), 0)
            else:
                self.assertEqual(path.read_bytes(), other.read_bytes())

