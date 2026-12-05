# SPEC-004 — Generation, media and cancellation

Requirements: FR05, FR06, FR04  
Architecture: ARCH-02, ARCH-03, ARCH-05  
Tests: T02, T04, T09  
Tasks: [V4-003](../tasks/V4-003.md), [V4-004](../tasks/V4-004.md)

## Contract and behavior
Validate inputs/settings, resolve runtime, synthesize or retrieve each turn, assemble actual PCM and cue timeline, emit progress, encode only requested formats, stage output and publish a unique directory on success. Maintain V3 filename/track semantics, H.264/AAC and three selectable subtitle tracks; see [JSON contract](../JSON_CONTRACT.md). Default Off is only a player disposition preference. Cancel during speech or FFmpeg; allow a native turn to finish when needed, clean child processes and staging, keep valid atomic cache. Failure/cancellation must not publish successful output. One generation job at a time. Report measured duration, no artificial padding.

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
