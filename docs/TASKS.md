# V4 task index

Resolve exactly one task ID. This replaces the old monolithic backlog; original record is preserved in [history](history/V4_TASK_RECORD.md). Do not rerun V4-001 by default. See [STATUS](STATUS.md) for evidence semantics.

| Task | Scope | Dependencies | State |
|---|---|---|---|
| [V4-001](tasks/V4-001.md) | Foundation | none | RECORDED_IMPLEMENTED |
| [V4-002](tasks/V4-002.md) | Domain and application | V4-001 | RECORDED_IMPLEMENTED |
| [V4-003](tasks/V4-003.md) | PCM, cache and media | V4-002 | RECORDED_IMPLEMENTED |
| [V4-004](tasks/V4-004.md) | CPU worker | V4-003 | RECORDED_IMPLEMENTED |
| [V4-005](tasks/V4-005.md) | DirectML feasibility | V4-004 | BLOCKED |
| [V4-006](tasks/V4-006.md) | CUDA feasibility and local follow-up | V4-004 | LOCAL_VERIFIED |
| [V4-007](tasks/V4-007.md) | Runtime selection | V4-005 and V4-006 outcomes (not universal GPU support) | RECORDED_IMPLEMENTED |
| [V4-008](tasks/V4-008.md) | Desktop and preferences | V4-007 | RECORDED_IMPLEMENTED |
| [V4-009](tasks/V4-009.md) | Setup per profile | V4-007, V4-008 | PARTIAL |
| [V4-010](tasks/V4-010.md) | Benchmark and release candidate | V4-009; V4-011 before user-facing release | PARTIAL |
| [V4-011](tasks/V4-011.md) | Setup orchestration and documentation | V4-009 CPU baseline and V4-006 local CUDA result; owner approval | PROPOSED |
| [V4-012](tasks/V4-012.md) | Runtime naming cleanup | V4-011 review; owner approval | PROPOSED |

## Recommended next request
`Review V4-011 according to AGENTS.md. Read only; report scope, references, current gaps, implementation plan and acceptance criteria. Do not modify files.`

After approval: `Implement only V4-011 according to AGENTS.md and its task references. Run required tests and stop for review.`

V4-012 is optional and separate. V4-010 remains open for benchmark/release. Do not assume dependencies are accepted merely because source exists.
