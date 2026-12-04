import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry
from gym_listening.infrastructure.hardware.selection import RuntimeSelection


class RuntimeSelectionTests(unittest.TestCase):
    def setUp(self):
        self.registry = Mock(spec=CpuRegistry)
        self.registry.python = Path("cpu-python")
        self.registry.cuda_registry.return_value.python = Path("missing-cuda-python")
        self.selection = RuntimeSelection(self.registry)
        self.lesson = Path("fixture.json")
        self.proof = dict(type="completed", providers=["CPUExecutionProvider"], rate=24000,
                          node_executions={"CPUExecutionProvider": 2},
                          voice_frames={"am_fenrir": 100, "am_michael": 120})

    def test_explicit_gpu_fails_before_worker_for_probe_and_generation(self):
        for requested in ("directml", "cuda"):
            for lesson in (None, self.lesson):
                with self.subTest(requested=requested, lesson=lesson):
                    events = list(self.selection.events(requested, lesson=lesson))
                    self.assertEqual([e["type"] for e in events], ["runtime_unavailable", "failed"])
                    self.assertEqual(events[-1]["requested_runtime"], requested)
                    self.assertIsNone(events[-1]["selected_runtime"])
        self.registry.start.assert_not_called()

    def test_auto_probes_before_generation_and_explains_choice(self):
        probe = Mock()
        probe.events.return_value = iter([self.proof])
        generation = Mock()
        generation.events.return_value = iter([dict(type="completed", cache_hits=1)])
        self.registry.start.side_effect = [probe, generation]
        events = list(self.selection.events("auto", lesson=self.lesson))
        self.assertEqual([e["profile"] for e in events if e["type"] == "runtime_unavailable"],
                         ["directml", "cuda"])
        self.assertEqual([c.kwargs["lesson"] for c in self.registry.start.call_args_list],
                         [None, self.lesson])
        self.assertEqual(events[-1]["requested_runtime"], "auto")
        self.assertEqual(events[-1]["selected_runtime"], "cpu")

    def test_cuda_requires_profiled_cuda_nodes(self):
        cuda = self.registry.cuda_registry.return_value
        cuda.python = Path(sys.executable)
        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        for count, expected in ((0, "failed"), (2, "completed")):
            nodes = {"CUDAExecutionProvider": count, "CPUExecutionProvider": 1}
            cuda.start.return_value.events.return_value = [dict(self.proof, providers=providers, node_executions=nodes)]
            events = list(self.selection.events("cuda"))
            self.assertEqual(events[-1]["type"], expected)
        self.registry.start.assert_not_called()

    def test_failed_or_unverified_probe_prevents_generation(self):
        for result in (dict(type="failed", message="CPU provider DLL load failed"),
                       dict(self.proof, node_executions={}), dict(self.proof, voice_frames={})):
            with self.subTest(result=result):
                self.registry.reset_mock()
                self.registry.start.return_value.events.return_value = iter([result])
                events = list(self.selection.events("auto", lesson=self.lesson))
                self.assertEqual(events[-1]["type"], "failed")
                self.assertNotIn("runtime_selected", [event["type"] for event in events])
                self.registry.start.assert_called_once()

    def test_cancel_after_probe_prevents_generation(self):
        self.registry.start.return_value.events.return_value = iter([self.proof])
        for event in self.selection.events("cpu", lesson=self.lesson):
            if event["type"] == "runtime_selected":
                self.selection.cancel()
        self.assertEqual(event["type"], "cancelled")
        self.registry.start.assert_called_once()

    def test_cli_diagnostics_missing_runtime(self):
        with TemporaryDirectory() as root:
            process = subprocess.run([sys.executable, "-B", "-m", "gym_listening.main",
                                      "--diagnostics", "--root", root], capture_output=True,
                                     text=True, encoding="utf-8", env=dict(os.environ,
                                     PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src")))
        self.assertEqual(process.returncode, 1, process.stderr)
        events = [json.loads(line) for line in process.stdout.splitlines()]
        self.assertEqual(events[0]["type"], "host")
        self.assertEqual(events[-1]["type"], "failed")
        self.assertIn(".venv_v4_cpu", events[-1]["message"])
