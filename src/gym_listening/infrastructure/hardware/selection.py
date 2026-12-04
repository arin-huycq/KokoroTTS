"""Runtime selection and structured diagnostics for the supported V4 profiles."""

from pathlib import Path

from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import Settings

from .cpu_registry import CpuJob, CpuRegistry


GPU_BLOCKERS = {
    "directml": ("V4-005", "Kokoro 0.6.1 requires CPU onnxruntime alongside "
                  "onnxruntime-directml. No verified single-ORT DirectML profile."),
}
PROFILES = ("cpu", "auto", *GPU_BLOCKERS, "cuda")


class RuntimeSelection:
    """One request. Iterate events on a background reader and call cancel to stop."""

    def __init__(self, registry: CpuRegistry):
        self.cpu = registry
        self.active: CpuJob | None = None
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True
        active = self.active
        if active is not None:
            active.cancel()

    def _worker_events(self, registry, lesson, settings, resources, **options):
        self.active = registry.start(lesson=lesson, settings=settings, resources=resources, **options)
        try:
            if self.cancelled:
                self.active.cancel()
            yield from self.active.events()
        finally:
            self.active = None

    def events(self, requested: str, *, lesson: Path | None = None,
               settings: Settings = Settings(), resources: CpuResources | None = None,
               preview_voice: str | None = None, online: bool = False):
        if requested not in PROFILES:
            raise ValueError(f"Unknown runtime: {requested}")
        context = {"requested_runtime": requested}
        for profile in (GPU_BLOCKERS if requested == "auto" else (requested,)):
            if profile in GPU_BLOCKERS:
                task, reason = GPU_BLOCKERS[profile]
                yield dict(type="runtime_unavailable", profile=profile, evidence=task,
                           reason=reason, available=False, **context)
                if requested != "auto":
                    yield dict(type="failed", message=reason, selected_runtime=None, **context)
                    return

        if settings.engine == "Edge TTS":
            if requested == "cuda":
                yield dict(type="failed", message="Select offline Kokoro for CUDA", **context)
                return
            if not online:
                yield dict(type="failed", message="Edge TTS requires explicit online consent", **context)
                return
            try:
                for event in self._worker_events(self.cpu, lesson, settings, resources, online=True, preview_voice=preview_voice):
                    yield dict(event, selected_runtime="edge-online", **context)
            except (OSError, ValueError) as exc:
                yield dict(type="failed", message=str(exc), **context)
            return
        for candidate in (("cuda", "cpu") if requested == "auto" else (requested,)):
            registry = self.cpu.cuda_registry() if candidate == "cuda" else self.cpu
            if candidate == "cuda" and not registry.python.is_file():
                reason = f"CUDA runtime is missing: {registry.python}"
                yield dict(type="runtime_unavailable", profile=candidate, reason=reason, available=False, **context)
                if requested == "auto":
                    continue
                yield dict(type="failed", message=reason, selected_runtime=None, **context)
                return
            for event in self._verified_job(candidate, registry, lesson, settings, resources, preview_voice, context):
                if (requested == "auto" and candidate == "cuda" and event["type"] == "failed"
                        and event.get("stage") == "probe" and not self.cancelled):
                    yield dict(type="runtime_unavailable", profile=candidate, reason=event["message"],
                               available=False, **context)
                    break
                yield event
            else:
                return

    def _verified_job(self, candidate, registry, lesson, settings, resources, preview_voice, context):
        stage = "probe"
        try:
            yield dict(type="probing", profile=candidate, python=str(registry.python), **context)
            if self.cancelled:
                yield dict(type="cancelled", stage=stage, **context)
                return
            for event in self._worker_events(registry, None, settings, resources):
                if event["type"] != "completed":
                    yield dict(event, stage=stage, **context)
                    if event["type"] in ("failed", "cancelled"):
                        return
            # Require measured placement and both voices before announcing availability.
            nodes = event.get("node_executions", {})
            frames = event.get("voice_frames", {})
            provider = "CUDAExecutionProvider" if candidate == "cuda" else "CPUExecutionProvider"
            providers = event.get("providers", [])
            if (providers[:1] != [provider] or set(nodes) - {provider, "CPUExecutionProvider"}
                    or nodes.get(provider, 0) <= 0 or event.get("rate") != 24000
                    or any(frames.get(voice, 0) <= 0 for voice in ("am_fenrir", "am_michael"))):
                yield dict(type="failed", message=f"{candidate.upper()} probe returned incomplete execution evidence",
                           stage=stage, selected_runtime=None, **context)
                return
            if self.cancelled:
                yield dict(type="cancelled", stage=stage, **context)
                return
            verified = dict(event, type="runtime_selected", selected_runtime=candidate,
                            available=True, python=str(registry.python), **context)
            yield verified
            if lesson is None and preview_voice is None:
                yield dict(verified, type="completed")
                return
            stage = "preview" if preview_voice is not None else "generate"
            if self.cancelled:
                yield dict(type="cancelled", stage=stage, **context)
                return
            options = {"preview_voice": preview_voice} if preview_voice is not None else {}
            for event in self._worker_events(registry, lesson, settings, resources, **options):
                yield dict(event, stage=stage, selected_runtime=candidate, **context)
        except (OSError, ValueError) as exc:
            yield dict(type="failed", message=str(exc), stage=stage,
                       python=str(registry.python), **context)
