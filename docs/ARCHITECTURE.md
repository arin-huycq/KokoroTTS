# Architecture — V4 design and implementation map


## Current implementation map (snapshot e1e3a786)
The original target below remains design intent. The source currently contains these concrete components; names ending in CPU are historical names, not CPU-only behavior.

| ID | Responsibility | Current implementation |
|---|---|---|
| ARCH-01 | Composition and GUI | `Run_V4.bat` -> system `py -3.12` -> `src/gym_listening/main.py` -> `presentation/desktop.py` |
| ARCH-02 | Domain and application | `domain/lesson.py`, `settings.py`, `validation.py`, `audio.py`, `resources.py`; `application/ports.py`, `speech.py`, `generation.py` |
| ARCH-03 | Runtime selection and worker boundary | `infrastructure/hardware/selection.py` (`RuntimeSelection`), `cpu_registry.py` (`CpuRegistry`, `CpuJob`), `inventory.py`; `infrastructure/worker/cpu.py` |
| ARCH-04 | Synthesis adapters | `infrastructure/tts/cpu.py` (`CpuEngine`, CPU and CUDA), `edge.py` (`EdgeEngine`) |
| ARCH-05 | Storage and media | `infrastructure/storage/paths.py`, `assets.py`, `lesson_json.py`, `pcm_cache.py`, `preferences.py`; `infrastructure/media/renderer.py`, `text_tracks.py` |
| ARCH-06 | Setup | `scripts/setup_v4.py:main` dispatches CPU `setup()` or lazy-imports `scripts/cuda_setup.py:install_cuda`; verifies assets and runtime. No Setup_V4.bat in snapshot. |
| ARCH-07 | Benchmark and packaging | `scripts/benchmark_v4.py`, `benchmark_metrics.py`, `package_rc.py`; benchmark currently CPU-only; release manifest references missing `docs/RELEASE_CANDIDATE.md`. |

All abbreviated package paths above are relative to `src/gym_listening/`. Current identifiers are not rename requests.

### Setup call flow (observed)
`py -3.12 scripts/setup_v4.py --profile cpu --install --download-assets` -> argument parsing -> `setup()` -> verified assets -> `.venv_v4_cpu` -> locked dependencies -> pip check -> FFmpeg -> CPU probe. CUDA `--profile cuda --install` -> `generation_slot` -> `prepare_assets` -> `install_cuda` -> `.venv_v4_cuda` -> single GPU ORT + local Kokoro variant -> CUDA probe. `--verify` does not install; no flags is plan only. Setup requires explicit install and asset download flags. CUDA does not automatically install CPU. DirectML is blocked.

### Runtime call flow (observed)
`Run_V4.bat` -> `main()` -> `Desktop` -> `RuntimeSelection.events()` -> `CpuRegistry` or `cuda_registry()` -> selected executable -> subprocess worker -> `CpuEngine` with explicit provider -> Kokoro -> generation/cache/renderer. Auto explains DirectML blocker then probes CUDA then CPU; explicit CUDA fails visibly; failure after successful selection does not restart on CPU. Probe and generation use separate workers. CUDA device_id is currently 0; adapter identity must not be inferred from this index. Edge uses CPU worker with online consent. See SPEC-002 and SPEC-003.

## Package layout (original target)
```text
src/gym_listening/
  __init__.py
  main.py                  # composition root / launcher
  presentation/            # Tkinter, event polling, view models
  application/             # generation, preview, benchmark, ports
  domain/                  # lesson, settings, job state, validation
  infrastructure/
    hardware/              # probe, runtime selection, session factory
    tts/                   # Kokoro and optional Edge adapters
    media/                 # PCM, FFmpeg, subtitle writer
    storage/               # cache, config, model manifest
    worker/                # subprocess protocol and cancellation
requirements/              # per-runtime lock files, optional Edge
scripts/                   # setup, probe, benchmark
tests/                     # unit, integration, fixtures
```
Dependency direction: presentation -> application -> domain; infrastructure implements application ports and uses domain types; composition root wires implementations. Domain imports neither Tkinter nor ONNX Runtime nor FFmpeg. Application orchestrates through Protocol interfaces. One desktop application, not distributed services.

## Runtime boundary
Launcher/UI uses a dedicated V4 environment or stdlib Python. A worker runs using the selected runtime's own Python executable. CPU, DirectML, CUDA environments must not share site-packages. A runtime registry records executable path, package versions, probe status, adapter identity and failure reason. Use subprocess argument lists, never shell=True. Resolve paths from installation root, not current working directory. Workers emit JSON Lines on stdout; diagnostics on stderr; no arbitrary commands from lesson files. On Windows, manage child FFmpeg process cleanup on cancel/exit; ensure graceful termination first, forced termination with bounded timeout only when necessary. Tkinter polls queue via after(). Only one generation job at once. Preview uses same runtime validation. Never call Tk methods from workers.

## Ports (conceptual)
- TtsEngine.synthesize(text, voice, speed) -> mono samples + sample_rate
- RuntimeRegistry.probe(profile) -> available, actual providers, reason, adapter evidence
- Cache.get/put(key, pcm); MediaRenderer.encode(request, cancel); SettingsStore.load/save
- GenerationService.run(request, progress, cancellation) -> result; injected ports for tests

## Job flow
Validate lesson/settings -> resolve runtime -> explicit fallback decision if needed -> load model once -> synthesize/cache per turn -> write PCM and cue timeline -> encode selected formats -> publish unique output directory -> done. State: idle, probing, running, encoding, cancelling, cancelled, failed, completed. Staging directory on same filesystem; rename only on complete; atomic cache writes survive cancelled jobs. Keep cache separate from final outputs. Output format compatibility described in JSON_CONTRACT. Keep V3 root model files read-only or allow explicit path reuse; V4 defaults to separate runtime/config/cache/output directories. Never delete old environment or model on migration.

## Migration map (observed V3 functions)
Use the V3 reference branch defined in AGENTS.md (`feature/gpu-acceleration`); verify these historical function names against the actual baseline commit before extraction.
| V3 source | V4 target |
|---|---|
| load_lesson, resolve_voices, clean_text | domain validation + application voice selection |
| Provider | infrastructure/tts + hardware/session factory |
| render | application generation + cache/media ports |
| stamp, write_texts, ff_run | infrastructure/media |
| settings | infrastructure/storage |
| gui, main | presentation + composition root |
| setup_kokoro.py, verify_setup.py | scripts/setup and probe |

Extract CPU behavior first with regression tests. Avoid introducing new TTS features or changing lesson content during refactor.
