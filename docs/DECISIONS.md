# Architecture decisions — original decisions and updates

| ADR | Decision | Reason / status |
|---|---|---|
| 001 | Preserve V3 in release/v3; develop V4 separately | Original proposal; superseded by ADR 010 |
| 002 | Modular desktop monolith | Avoid unnecessary services; isolate hardware/media logic |
| 003 | Separate V4 runtime environments and worker subprocess | ORT distribution conflicts and resource isolation; implemented for CPU/CUDA in snapshot |
| 004 | DirectML first, CUDA optional, CPU baseline | Original multi-vendor target; superseded locally by CPU/CUDA; DirectML blocked (see updates) |
| 005 | Preserve lesson schema v1 and output semantics | No impact to English learning project |
| 006 | Explicit fallback and real GPU profiling | Avoid falsely claiming GPU based on provider availability |
| 007 | Resource control including FFmpeg threads | User's CPU contention concern; defaults proposed, benchmark pending |
| 008 | Keep license selection deferred | User prioritizes technical work; respect third-party terms |
| 009 | V4 config/cache/output isolated; reuse models explicitly | No damage to V3; no duplicate download required if valid |

| 010 | Preserve V3 in `feature/gpu-acceleration`; develop V4 on a separate branch (`develop/v4` proposed) | User confirmed V3 and V4 branches; supersedes ADR 001; exact live branch tips not independently verified |

Baseline observed: ZIP commit d6f3397 includes single V3 script, setup/verify scripts, two samples, schema and gitignore; separate patch locks 17 CPU dependencies and makes Edge optional. User confirmed app launch after patch, not full clean install. No V4 code or GPU test performed. Record superseding decisions with evidence; do not rewrite historical results.

ADR 001 clarification from the project owner: feature/gpu-acceleration is the
existing V3 preservation branch referred to above as release/v3. V4 work
continues on develop/v4.

ADR 004 update (V4-005): Keep DirectML unavailable for kokoro-onnx 0.6.1.
The ordinary Windows wheel resolver selects both CPU ORT and DirectML ORT.
The evidence and criteria for reconsidering this version-specific decision
are recorded in HARDWARE_COMPATIBILITY.md.

ADR 004 update (V4-006): Keep CUDA unavailable for the tested Windows profile.
Neither resolver plan yields a single GPU ORT distribution with Kokoro 0.6.1,
and driver 512.78 is below the selected PyPI CUDA build family's requirement.
See HARDWARE_COMPATIBILITY.md for verification and reopening criteria.

ADR 006 update (V4-007): Explicit unavailable GPU requests fail immediately.
Auto explains each blocked GPU profile and permits CPU only after a successful
two-voice probe with CPU node placement. CPU remains the default CLI profile.

ADR 009 update (V4-008): The desktop imports V3 preferences into memory only
when the V4 configuration file is absent. Explicit Save settings writes a
separate V4 file atomically. Tests verified the V3 file remains byte-identical
and a failed V4 replacement preserves the previous file.

ADR 003/009 update (V4-009): The CPU-only lock is verified in a clean V4
environment. Reuse the upstream model-files-v1.1 asset pair after checking
GitHub release sizes and SHA-256. Explicit downloads publish only verified
files under v4_data/models. Edge remains an opt-in dependency.

V4-006 follow-up: local CUDA 11 profile passed both voices on GTX 1660 Ti with driver 512.78. ORT measured 4392 CUDA and 458 CPU executions. Generate wrote a one-turn WAV with zero cache hits.

## Documentation migration and current clarifications
- ADR 010 clarification: the owner confirmed `develop/v4` exists and is the V4 working branch. The current V3 commit is still to be resolved locally; do not recreate branches.
- ADR 004 follow-up: the source contains the local CUDA 11 packaging variant described in HARDWARE_COMPATIBILITY.md. The earlier CUDA blocker is historical for the original wheel plan. DirectML remains blocked.
- ADR 006 follow-up: current Auto reports DirectML unavailable, probes CUDA then CPU; no silent job restart.
- ADR 011 (proposed documentation organization): task index + per-task references + per-feature specifications + traceability; preserve original IDs and history. No product behavior is changed by this migration.
- Proposed automatic setup UX (V4-011) and naming cleanup (V4-012) are separate tasks; owner approval required before implementation.
