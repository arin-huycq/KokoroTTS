# Hardware compatibility — proposed, not certified

| Runtime | Candidate hardware | Package | State |
|---|---|---|---|
| CPU | Windows x64 supported CPU | onnxruntime | V4 verified on Windows 10 x64 build 19045 with the isolated V4-009 CPU lock |
| DirectML | DirectX 12 capable NVIDIA/AMD/Intel adapters | onnxruntime-directml | Blocked with kokoro-onnx 0.6.1 at dependency resolution (V4-005); T06 untested |
| CUDA | Compatible NVIDIA GPU | onnxruntime-gpu | Verified on GTX 1660 Ti (512.78), CUDA 11.8, cuDNN 8, ORT 1.20.1 and the local Kokoro packaging variant. |
| OpenVINO / WinML | Future adapters | TBD | Deferred |

Use .venv_v4_cpu, .venv_v4_dml, .venv_v4_cuda. Install one ORT distribution per environment. Kokoro may declare a dependency on CPU ORT: inspect exact wheel METADATA, resolver output, pip check, and supported integration path before approving a GPU profile. If conflict cannot be solved cleanly, stop and record blocker rather than installing conflicting wheels or silently bypassing dependencies. Do not copy CPU lock blindly to GPU. V3 lock is a baseline only. Pin verified package versions separately after clean installation. GPU packages and driver compatibility must be checked at implementation time.

## Detection and selection
Detect OS/architecture and adapters (DXGI/Windows diagnostics, optional nvidia-smi for CUDA only; no hard requirement). Separate detected hardware, installed providers, successful session creation and real inference. DirectML device_id follows DXGI adapter enumeration, not Task Manager or CUDA index; hybrid laptops may otherwise select iGPU. If mapping cannot be proven, label adapter unknown and expose diagnostic choice; do not claim discrete GPU. Auto prefers a verified GPU profile (DirectML first for initial implementation; CUDA optional), then CPU only under explicitly documented auto policy; explicit GPU selection must fail visibly or ask before fallback. Record partial CPU graph placement separately from whole-job fallback.

## Session configuration
Upstream Kokoro example uses Kokoro.from_session(session, voices_path); verify this API in exact installed version before adopting. Use explicit ORT InferenceSession and provider list; DirectML requires ORT_SEQUENTIAL and enable_mem_pattern=False. Serialize calls on DML session. Configure CPU intra-op threads and inter-op=1, consider disabling spinning; resource limits do not cap overall CPU%. CUDA requires matching DLLs and GPU kernels; nvidia-smi CUDA version is driver capability, not installed toolkit. Never auto-install driver or global runtime. For strict probes, disable automatic provider fallback where supported, inspect actual session providers, run valid speech inference, use ORT profiling to confirm GPU nodes executed. CPU-only placement is not GPU success; partial placement is reported. Cache hits cannot demonstrate inference. Capture diagnostics without personal lesson text.

## References (upstream docs; exact V4 compatibility unverified)
- https://onnxruntime.ai/docs/execution-providers/DirectML-ExecutionProvider.html (DML options; maintenance, WinML future direction)
- https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html (version compatibility)
- https://onnxruntime.ai/docs/get-started/with-python.html (one package per environment)
- https://github.com/thewh1teagle/kokoro-onnx/blob/main/examples/with_session.py (session injection example)

No claim of CUDA/DML speed or universal support until tested. Windows 10 support depends on chosen packages and driver. CPU fallback always remains a supported design path.

## Historical verification and feasibility records

Entries below describe the state at each task; later observations supersede earlier blockers for the tested CUDA profile only.

### V4-004 local CPU verification

Windows x64, Python 3.12.10, kokoro-onnx 0.6.1, onnxruntime 1.32.0, numpy 2.5.5.
On the existing CPU environment, Kokoro.from_session accepted a CPU-only session.
For the probe sentence, Fenrir returned 43744 frames and Michael returned 51712
at 24000 Hz. ORT profiling attributed all 4750 recorded node executions to
CPUExecutionProvider. Observed worker priority was below normal, with 4 ORT
intra-op threads and 1 inter-op thread; FFmpeg was configured for 2 threads.
This is a local smoke test. Fresh CPU installation and GPU profiles remain pending.

### V4-005 DirectML feasibility on Windows x64, Python 3.12.10

The kokoro_onnx 0.6.1 wheel declares an unconditional requirement on
onnxruntime>=1.20.1. Its gpu extra names onnxruntime-gpu and has no DirectML
option. The installed Kokoro.from_session(session, voices_path) API accepts an
explicit session, but the wheel metadata still requires the CPU distribution.

To reproduce the resolver plan without installing packages, run:

    python -m pip install --dry-run --ignore-installed --only-binary=:all: --index-url https://pypi.org/simple kokoro-onnx==0.6.1 onnxruntime-directml==1.24.4

The actual probe allowed pip to select the DirectML version. Pip selected
onnxruntime_directml-1.24.4-cp312-cp312-win_amd64 and onnxruntime 1.32.0
together. The resolver succeeded, but its plan violates the one-ORT-distribution
requirement. No DML environment or lock was created. The existing CPU environment
passed pip check. Its provider list did not include DmlExecutionProvider.

Windows reported Intel UHD Graphics 630 (26.20.100.6911) and NVIDIA GeForce
GTX 1660 Ti (30.0.15.1278). Adapter enumeration does not verify a DXGI
device_id, driver compatibility or GPU execution. No DML session, audio,
node profile or timing was obtained. Reopen this spike when a supported
Kokoro dependency path resolves to the DirectML distribution alone. Then test
in a clean environment with pip check, identify the DXGI adapter, synthesize
uncached speech and inspect node placement as specified in T06.

### V4-006 CUDA feasibility on Windows x64, CPython 3.12.10

The installed kokoro-onnx 0.6.1 METADATA requires onnxruntime>=1.20.1
unconditionally. Its gpu extra adds onnxruntime-gpu>=1.20.1 only when
platform_machine equals x86_64 and sys_platform differs from darwin. This
interpreter reports AMD64. Kokoro.from_session supports session injection,
which does not change these installation requirements.

Reproduce the two independent PyPI resolver checks without installing packages:

    python -m pip install --dry-run --ignore-installed --only-binary=:all: --index-url https://pypi.org/simple "kokoro-onnx[gpu]==0.6.1"
    python -m pip install --dry-run --ignore-installed --only-binary=:all: --index-url https://pypi.org/simple kokoro-onnx==0.6.1 onnxruntime-gpu==1.32.0

The first plan selected CPU ORT 1.32.0 alone. Explicitly requesting the GPU
distribution selected both onnxruntime 1.32.0 and the CPython 3.12 win_amd64
onnxruntime-gpu 1.32.0 wheel. This violates the one-ORT-per-runtime rule.
The existing CPU environment passed pip check and listed no CUDA provider.

nvidia-smi reported GeForce GTX 1660 Ti, driver 512.78 and driver CUDA
capability 11.6. The published default PyPI CUDA build family for ORT 1.27+
is CUDA 13, beyond this driver's capability. Windows where.exe did not locate
cudart64_13.dll, cudart64_12.dll, cudnn64_9.dll or nvcc on PATH. This lookup
does not inventory other directories or establish whether a toolkit is installed.
See the [ORT CUDA requirements](https://onnxruntime.ai/docs/execution-providers/CUDA-ExecutionProvider.html)
and [NVIDIA driver compatibility table](https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html).

No CUDA environment was created. T07 has no session, DLL-load, real speech,
kernel-placement or timing result. Revisit with a supported single-ORT package
plan and a compatible driver/runtime combination. Then validate in a clean
environment with pip check, uncached speech and an ORT profile attributing
node executions to CUDA, reporting any CPU placement separately.

## V4-007 runtime selection

The default CLI profile is cpu. Use --runtime auto to consider DirectML, CUDA,
then CPU. Auto reports a missing or failed CUDA probe before trying CPU.
Explicit CUDA fails visibly if the required GPU execution evidence is missing.
DirectML remains unavailable. Local CPU and CUDA profiles verify both voices
and node placement before generation. The probe and generation
use separate workers, so generation loads the model again. Cancellation stops the request. Events include requested_runtime; runtime_selected
identifies the verified profile. Session events identify providers and resource
settings. The probe node counts describe probe speech only.

From the source root with PYTHONPATH=src:

    python -m gym_listening.main --diagnostics
    python -m gym_listening.main --probe --runtime directml
    python -m gym_listening.main --runtime auto --lesson lessons/W01-D01_SAMPLE.json

Diagnostics enumerates Windows display names and then runs the Auto probe.
Display names do not establish provider availability or DXGI device ordinals.
The default CPU executable remains .venv_v4_cpu/Scripts/python.exe; pass
--cpu-python with an explicit absolute path to verify a different local CPU
interpreter. Exit codes are 0 for completion, 1 for failure and 2 for cancellation.

## Current CUDA follow-up (snapshot)
The original V4-006 blocker is superseded for one locally tested CUDA 11 profile only. `scripts/cuda_setup.py` fetches the pinned Kokoro 0.6.1 source archive with SHA-256 verification, changes its version to `0.6.1+v4.cuda11` and replaces the CPU ORT requirement with `onnxruntime-gpu==1.20.1`. The project uses the hash-pinned Microsoft CUDA 11 wheel and local NVIDIA DLL packages from `requirements/cuda11-win-py312.txt`, not the default CUDA 12/13 PyPI build. Do not generalize the tested profile to all NVIDIA GPUs or drivers. `pip check`, single distribution and real uncached speech are mandatory. CUDA dependency list is not a complete transitive lock. DirectML remains blocked; no DML environment verified. The runtime code selects CUDA device_id=0; discrete adapter identity is not proven by that index. Historical local result: GTX 1660 Ti, driver 512.78, 4392 CUDA / 458 CPU node executions, two voices, one-turn WAV with zero hits (reported in original TASKS.md). Node counts are not utilization or time shares. Fresh independent CUDA install and full GPU benchmark remain open.

Current Auto implementation: DirectML blocker diagnostic -> CUDA probe -> CPU probe if CUDA missing/fails before generation. No implicit fallback after generation starts. Earlier DirectML-first language describes original design intent.
