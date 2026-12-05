# SPEC-007 — Benchmark and release

Requirements: FR10, FR04, FR09  
Architecture: ARCH-07  
Tests: T12, T15  
Tasks: [V4-010](../tasks/V4-010.md)

## Contract and behavior
Use reproducible synthetic ~200-turn fixture and same assets/settings for each verified runtime. Cold cache, zero hits; measure load, synthesis, encoding and wall time separately, audio duration, real-time factor, CPU/RAM and GPU/VRAM if measured, actual probe placement, host and versions. Three repeats when feasible, median/range; never infer CPU load from node counts. Current benchmark script measures CPU default/limited only; GPU comparison remains open. Release source package must use explicit allowlist, include runnable setup guidance and all manifest files; exclude venvs, models, generated outputs, personal data and logs. Verify extracted candidate, document limitations, owner approves release.

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
