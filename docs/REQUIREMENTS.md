# Requirements — V4 target contract

Goal: produce 20–30 minute English IT listening audio locally while leaving resources for other desktop tasks. User observed about 80% CPU while rendering ~200 sentences; this is a report, not a benchmark or proof of hardware failure.

| ID | Requirement | Acceptance |
|---|---|---|
| FR01 | Import v1 JSON, browse/refresh samples, validate before work | Existing V3 sample files accepted; invalid data yields actionable error |
| FR02 | Kokoro offline English, speaker preview and role override | Both default voices produce valid 24 kHz mono PCM |
| FR03 | CPU / Auto / DirectML / CUDA runtime selection | CPU works alone; GPU modes shown as available only after runtime probe, no silent fallback |
| FR04 | Resource controls | Configurable CPU inference threads, FFmpeg threads and below-normal worker priority; log effective settings |
| FR05 | Generate MP3, MP4, optional WAV, 3 SRT and 2 TXT | Existing V3 filenames and tracks retained; formats individually selectable |
| FR06 | Progress, cancel, error, output directory | UI responsive; worker terminates or reports pending cancellation; failed jobs do not publish successful output |
| FR07 | Cache | Atomic per-turn writes, cache hit/miss logs, invalid data regenerated, optional clear when idle |
| FR08 | Settings | Persist validated settings; malformed values recover with warning; V3 config imported without overwriting it |
| FR09 | Setup and diagnostics | Isolated environments, explicit install consent, verified assets, actual smoke inference, actionable failures |
| FR10 | Benchmark | Cold-cache CPU vs GPU on same JSON, separate load/synthesis/encode times, evidence of provider placement |
| FR11 | Edge TTS | Optional online engine; no automatic switch from Kokoro; separate dependency verification |

Nonfunctional: Windows 10/11 x64 target (actual OS/driver compatibility to test); Python 3.12 baseline; no paid API, no required network after Kokoro setup, no admin/driver installation by app. Support Unicode paths. Keep V3 unaffected, no changes to learning progress. GPU speedup and CPU reduction are measured goals, not guarantees. Start with CPU parity, then DirectML, then CUDA; OpenVINO and GPU video encoding deferred. Default suggested CPU threads min(4, available logical CPUs), FFmpeg 2, below-normal worker priority; not a hard CPU percentage cap.

## Contract interpretation
FR01–FR11 retain their original IDs. Requirements describe intended behavior, not proof of implementation. DirectML is a target with a documented blocker, not a supported runtime. See [STATUS](STATUS.md). Auto is a documented selection policy, not permission to install or silently restart a failed job. The initial DirectML-first sequencing is historical; the current CPU/CUDA implementation is described in [ARCHITECTURE](ARCHITECTURE.md).

## Proposed refinement for owner approval (V4-011)
- FR09-A: Provide one user-facing setup entry point with a read-only installation plan, explicit consent and CPU-only support; retain the existing CLI for automation. No automatic driver changes.
- FR09-B: Detect candidate hardware, distinguish detection from verified inference, and offer only supported runtime installation options. A failed CUDA install must not invalidate a healthy CPU installation.
- FR09-C: A fresh checkout must have an actionable setup/verify/run guide. Document platform, network/asset prerequisites, rerun behavior, failure and recovery.
These refinements are proposed, not implemented or approved release criteria until the owner approves V4-011.
