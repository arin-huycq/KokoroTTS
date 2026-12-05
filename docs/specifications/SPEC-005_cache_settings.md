# SPEC-005 — Cache and settings

Requirements: FR07, FR08  
Architecture: ARCH-05  
Tests: T03, T10  
Tasks: [V4-003](../tasks/V4-003.md), [V4-008](../tasks/V4-008.md)

## Contract and behavior
Cache per turn using engine/model/voice/provider identity and normalized input. Validate cached PCM; miss or corrupt entry regenerates; atomically replace validated data. Clear only while idle; no benchmark cache reuse. Save validated preferences atomically in V4 data; migrate V3 preferences into memory only if V4 config absent, never overwrite legacy file. Malformed preferences fall back with visible warning; failed save preserves prior contents. Separate cache/output/config from V3. See [conventions](../CONVENTIONS.md).

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
