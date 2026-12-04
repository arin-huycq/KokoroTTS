"""Launch isolated CPU workers and retain their last verified probe."""

import json
import os
import subprocess
from dataclasses import asdict
from pathlib import Path

from gym_listening.application.ports import ProbeResult
from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.storage.assets import asset_directory
from gym_listening.infrastructure.storage.paths import V4Paths


class CpuJob:
    def __init__(self, process):
        self.process = process

    def cancel(self) -> None:
        """Signal cancellation immediately. Native synthesis may finish its current turn."""
        self.process.stdin.close()

    def events(self):
        """Blocking iterator for a background reader. Always drain through the terminal event."""
        terminal = None
        try:
            for line in self.process.stdout:
                event = json.loads(line)
                if event["type"] in ("completed", "cancelled", "failed"):
                    terminal = event
                else:
                    yield event
            code = self.process.wait()
            if terminal is None or code != {"completed": 0, "cancelled": 2, "failed": 1}[terminal["type"]]:
                yield dict(type="failed", message=f"CPU worker exited unexpectedly ({code})")
            else:
                yield terminal
        finally:
            self.cancel()
            self.process.stdout.close()


class CpuRegistry:
    def __init__(self, root: Path, *, assets: Path | None = None, python: Path | None = None, runtime: str = "cpu"):
        if runtime not in ("cuda", "cpu"):
            raise ValueError(f"Unknown local runtime: {runtime}")
        self.runtime = runtime
        self.paths = V4Paths.from_install_root(root)
        self.root = root
        self.assets = assets or asset_directory(root)
        self.python = python or (self.paths.cuda_runtime if runtime == "cuda" else self.paths.cpu_runtime) / "Scripts" / "python.exe"
        if not self.python.is_absolute() or not self.assets.is_absolute():
            raise ValueError("CPU runtime and asset paths must be absolute")
        self.last_probe = None

    def cuda_registry(self):
        return CpuRegistry(self.root, assets=self.assets, runtime="cuda")

    def start(self, *, lesson: Path | None = None, settings: Settings = Settings(),
              resources: CpuResources | None = None, preview_voice: str | None = None,
              online: bool = False) -> CpuJob:
        if not self.python.is_file():
            raise FileNotFoundError(f"{self.runtime.upper()} runtime is missing: {self.python}")
        package = Path(__file__).resolve().parents[2] / "__init__.py"
        # Import only this package, even when the launcher is in a different venv.
        bootstrap = (
            "import importlib.util as u,sys,runpy;"
            "s=u.spec_from_file_location('gym_listening',sys.argv[1]);"
            "m=u.module_from_spec(s);sys.modules[s.name]=m;s.loader.exec_module(m);"
            "runpy.run_module('gym_listening.infrastructure.worker.cpu',run_name='__main__')"
        )
        request = dict(action="probe" if lesson is None else "generate", root=str(self.root),
                       runtime=self.runtime, assets=str(self.assets), settings=asdict(settings),
                       resources=asdict(resources or CpuResources()))
        if preview_voice is not None:
            if lesson is not None:
                raise ValueError("Preview and lesson are separate actions")
            request.update(action="preview", preview_voice=preview_voice)
        request["online"] = online
        if lesson is not None:
            request["lesson"] = str(lesson.resolve())
        process = subprocess.Popen([str(self.python), "-I", "-B", "-X", "utf8", "-c", bootstrap, str(package)],
                                   cwd=self.root, env=dict(os.environ), stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, text=True, encoding="utf-8",
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            process.stdin.write(json.dumps(request) + "\n")
            process.stdin.flush()
        except OSError:
            process.stdin.close()
            process.stdout.close()
            process.wait()
            raise
        return CpuJob(process)

    def probe(self, profile: str) -> ProbeResult:
        if profile != self.runtime:
            return ProbeResult(False, (), f"Unsupported CPU registry profile: {profile}", None)
        try:
            for event in self.start().events():
                self.last_probe = event
        except OSError as exc:
            self.last_probe = dict(type="failed", message=str(exc))
        event = self.last_probe
        if event["type"] == "completed":
            return ProbeResult(True, tuple(event["providers"]), "Both voices passed real inference",
                               json.dumps(event["node_executions"]))
        return ProbeResult(False, (), event.get("message", event["type"]), None)
