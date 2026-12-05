# SPEC-001 — Lesson input and speech preparation

Requirements: FR01, FR02  
Architecture: ARCH-02, ARCH-05  
Tests: T01, T02  
Tasks: [V4-002](../tasks/V4-002.md)

## Contract and behavior
Accept UTF-8 or BOM JSON, validate shape and semantic constraints before work, preserve role order and resolve voices with the configured overrides. Prepare English speech using whitespace normalization, speed clamp and explicit pause precedence. Vietnamese text is output-only. Reject invalid speaker, version, numbers or missing fields with actionable feedback; do not start synthesis. Preserve sample compatibility and defaults. See [JSON contract](../JSON_CONTRACT.md) for exact rules. Successful result is a validated lesson and ordered speech inputs, not a generated file.

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
