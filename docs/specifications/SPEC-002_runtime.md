# SPEC-002 — Runtime selection and offline synthesis

Requirements: FR02, FR03, FR04  
Architecture: ARCH-03, ARCH-04  
Tests: T05, T06, T07, T08, T09  
Tasks: [V4-004](../tasks/V4-004.md), [V4-005](../tasks/V4-005.md), [V4-006](../tasks/V4-006.md), [V4-007](../tasks/V4-007.md), [V4-012](../tasks/V4-012.md)

## Contract and behavior
Preconditions: verified model pair, isolated interpreter and compatible runtime. Explicit CPU runs CPU only; explicit CUDA requires the CUDA environment and measured GPU node execution. Auto reports the DirectML blocker, probes CUDA and then CPU if CUDA is unavailable or probe fails before generation. Do not restart a failed generation on a different provider. Probe both Fenrir and Michael with uncached non-silent 24 kHz mono speech; verify actual session providers and node placement. Only then select runtime. Record requested/selected profiles, provider and effective thread/priority settings. Preview follows the same validation. Cancellation stops selection/work; no automatic installation. CPU fallback in Auto is policy, partial CPU node placement is not whole-job fallback. DirectML remains blocked; do not advertise it as available. Resource controls are not a CPU-percent cap. See [hardware compatibility](../HARDWARE_COMPATIBILITY.md).

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
