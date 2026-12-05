# V4 status and evidence ledger

Source snapshot: `KokoroTTS-develop-v4.zip`, commit `e1e3a786a4d875dca70b18cda9b537875e245936`. Owner confirmed V3 branch `feature/gpu-acceleration` and V4 branch `develop/v4`. Exact live branch tips and uncommitted changes unknown. Documentation migration only; no code or learning files changed.

Status meanings: RECORDED_IMPLEMENTED = code present and historical test record, not current independent approval; LOCAL_VERIFIED = historical real host evidence, not universal support; PARTIAL = remaining acceptance criteria; BLOCKED = known obstacle; PROPOSED = awaiting approval; READY_FOR_REVIEW = new evidence supplied, awaiting owner; ACCEPTED = owner explicitly approves. Do not retroactively mark historical tasks accepted.

| Evidence | Source | Boundary |
|---|---|---|
| V4-001 through 004: 3/12/18/24 tests at successive stages | original TASKS record | historical runs, not current counts |
| V4-005 DirectML resolution conflict | HARDWARE_COMPATIBILITY | T06 not run |
| V4-006 initial CUDA blocker, later local CUDA 11 success | original TASKS, hardware notes | GTX 1660 Ti/512.78; 4392 CUDA + 458 CPU executions; one-turn WAV, zero cache hits |
| V4-007/008: 29/36 tests | original TASKS | CPU baseline; hidden Tk, some mocked UI actions |
| V4-009: 42 tests; fresh Win10 x64 CPU install | original TASKS | original assets reused; downloads fixtures; Edge resolver only |
| V4-010 scripts/tests present | snapshot | no measured benchmark report; release manifest references missing document |
| V4-011/012 | proposed | not implemented |

Known documentation drift: root README still points at V3 scripts; old setup guide misidentifies GUI interpreter; old backlog/test plan headings say pending despite implementation records; earlier CUDA blocker was superseded locally. This migration corrects the agent docs and setup guide; V4-011 owns the root user README and installer implementation. DirectML-first design is not current behavior. CUDA requirements are not a complete transitive lock. No independent Windows or GPU tests performed during this documentation migration.

Next recommended: review then approve V4-011. Preserve the historical record at [history/V4_TASK_RECORD.md](history/V4_TASK_RECORD.md). For each new run append date, commit, task, host, commands, exit status, pass/fail/skip, artifacts, limits and owner decision. Never overwrite earlier evidence.
