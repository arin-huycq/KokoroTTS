"""Offline Kokoro CPU adapter. Loaded only in the worker interpreter."""

import json
import os
import sys
from collections import Counter
from importlib.metadata import packages_distributions, version
from pathlib import Path

from gym_listening.application.generation import SynthesisIdentity
from gym_listening.domain.audio import pcm16
from gym_listening.domain.resources import CpuResources
from gym_listening.infrastructure.storage.assets import MODEL, VOICES


CPU = "CPUExecutionProvider"


class CpuEngine:
    def __init__(self, assets: Path, resources: CpuResources, emit, profile: Path | None, runtime: str = "cpu"):
        cuda = runtime == "cuda"
        self.provider = "CUDAExecutionProvider" if cuda else CPU
        distribution = "onnxruntime-gpu" if cuda else "onnxruntime"
        if cuda:
            bins = sorted((Path(sys.prefix) / "Lib/site-packages/nvidia").glob("*/bin"))
            self.dll_handles = [os.add_dll_directory(str(folder)) for folder in bins]
            os.environ["PATH"] = os.pathsep.join([*map(str, bins), os.environ["PATH"]])
        distributions = packages_distributions().get("onnxruntime", [])
        if sorted(name.lower() for name in distributions) != [distribution]:
            raise RuntimeError(f"Expected the single {distribution} distribution, found {distributions}")
        import onnxruntime as ort
        from kokoro_onnx import Kokoro

        model = assets / MODEL.name
        voices = assets / VOICES.name
        model_digest = MODEL.verify(model)
        voices_digest = VOICES.verify(voices)
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = resources.inference_threads
        opts.inter_op_num_threads = 1
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        opts.add_session_config_entry("session.inter_op.allow_spinning", "0")
        if profile is not None:
            opts.enable_profiling = True
            opts.profile_file_prefix = str(profile)
        self.session = ort.InferenceSession(str(model), sess_options=opts, providers=([("CUDAExecutionProvider", {"device_id": 0, "cudnn_conv_algo_search": "HEURISTIC", "cudnn_conv_use_max_workspace": "0"}), CPU] if cuda else [CPU]))
        self.session.disable_fallback()
        if self.session.get_providers()[0] != self.provider:
            raise RuntimeError(f"Unexpected session providers: {self.session.get_providers()}")
        self.model = Kokoro.from_session(self.session, str(voices))
        self.emit = emit
        self.versions = {name: version(name) for name in ("kokoro-onnx", distribution, "numpy")}
        self.identity = SynthesisIdentity(self.versions["kokoro-onnx"], model_digest,
                                         voices_digest, f"{self.provider}/{ort.__version__}")
        actual = self.session.get_session_options()
        emit("session", requested=runtime, providers=self.session.get_providers(),
             versions=self.versions, intra_threads=actual.intra_op_num_threads,
             inter_threads=actual.inter_op_num_threads)

    def synthesize(self, text: str, voice: str, speed: float):
        self.emit("synthesizing", voice=voice)
        try:
            return self.model.create(text, voice=voice, speed=speed, lang="en-us")
        except Exception as exc:
            # Kokoro can include input text in its exception message.
            raise RuntimeError(f"Kokoro synthesis failed for {voice} ({type(exc).__name__})") from None

    def probe(self, cancel) -> dict:
        from gym_listening.application.generation import check_cancel

        frames = {}
        try:
            for voice in ("am_fenrir", "am_michael"):
                check_cancel(cancel)
                samples, rate = self.synthesize("The local speech check is ready.", voice, 1.0)
                pcm = pcm16(samples, rate)
                if not any(pcm):
                    raise RuntimeError(f"Silent {self.provider} probe for {voice}")
                frames[voice] = len(pcm) // 2
            check_cancel(cancel)
        finally:
            path = Path(self.session.end_profiling())
        counts = Counter(event["args"]["provider"] for event in json.loads(path.read_bytes())
                         if event.get("cat") == "Node" and event.get("args", {}).get("provider"))
        if counts[self.provider] <= 0 or set(counts) - {self.provider, CPU}:
            raise RuntimeError(f"Unexpected profiled node execution: {dict(counts)}")
        return dict(providers=self.session.get_providers(), node_executions=dict(counts), voice_frames=frames,
                    rate=24000, versions=self.versions)
