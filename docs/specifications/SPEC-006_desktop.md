# SPEC-006 — Desktop and optional online engine

Requirements: FR01, FR02, FR06, FR08, FR11  
Architecture: ARCH-01, ARCH-03, ARCH-04  
Tests: T01, T08, T10  
Tasks: [V4-008](../tasks/V4-008.md), [V4-009](../tasks/V4-009.md)

## Contract and behavior
GUI starts using system Python 3.12; worker uses chosen isolated interpreter. Browse/refresh JSON, validate, preview either voice, choose engine/runtime/resources/output settings, save and restore, generate, cancel, open output. Busy state prevents concurrent work; Tk updates only on UI thread via queue polling. Show errors, progress, selected runtime and terminal outcome. Edge requires explicit online consent before sending English text, never automatically switch from Kokoro; CPU environment only; missing package or declined consent fails visibly. Online synthesis is not verified by offline API checks.

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
