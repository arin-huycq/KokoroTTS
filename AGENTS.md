# AGENTS.md — Gym Listening Generator V4

## Identity and scope
- Repository: https://github.com/arin-huycq/KokoroTTS
- Working branch: `develop/v4`; protected V3 reference: `feature/gpu-acceleration` (`origin/feature/gpu-acceleration`).
- Windows desktop local TTS application; preserve V3 and schema v1. Do not rebuild V3 or restart completed work.
- Documentation baseline: uploaded V4 snapshot `e1e3a786a4d875dca70b18cda9b537875e245936`; not a claim about current remote HEAD.

## Routing and authority
Read [docs/CONVENTIONS.md](docs/CONVENTIONS.md), [docs/STATUS.md](docs/STATUS.md), [docs/TASKS.md](docs/TASKS.md) and [docs/DECISIONS.md](docs/DECISIONS.md) first. Resolve the requested ID in the task index; read its detail file and every referenced section/ID, including applicable tests and traceability rows. Inspect actual source and tests before planning. Do not load unrelated feature specifications by default.

| Concern | Source of truth |
|---|---|
| Product goals and constraints | [REQUIREMENTS](docs/REQUIREMENTS.md) |
| Feature behavior | [SPECIFICATIONS index](docs/specifications/README.md) |
| Technical boundaries | [ARCHITECTURE](docs/ARCHITECTURE.md), [DECISIONS](docs/DECISIONS.md) |
| Hardware eligibility | [HARDWARE_COMPATIBILITY](docs/HARDWARE_COMPATIBILITY.md) |
| Data contract | [lesson_schema.json](lesson_schema.json) for shape; [JSON_CONTRACT](docs/JSON_CONTRACT.md) for semantics |
| Task scope | [TASKS](docs/TASKS.md) -> task detail |
| Verification | [TEST_PLAN](docs/testing/TEST_PLAN.md), [TEST_CASES](docs/testing/TEST_CASES.md) |
| Cross-reference and evidence | [TRACEABILITY](docs/TRACEABILITY.md), [STATUS](docs/STATUS.md) |

A task cannot override a protected contract or accepted decision. Source code shows actual behavior, not automatic approval. A proposed spec is not a released feature. If requirements, decisions, specs or code disagree, report the conflict and ask before changing intended behavior. Missing references or unmet dependencies block affected implementation; do not invent requirements.

## Execution workflow
1. Inspect `git status --short`, `git branch --show-current`, `git branch -a`, `git rev-parse HEAD`. Stop before edits on the wrong branch or before overwriting unrelated changes. Resolve V3 ref using `git rev-parse --verify origin/feature/gpu-acceleration` or local branch when needed; record ref and SHA. Report stale/missing refs; ask before fetching. Compare via `git show <ref>:<path>` without switching V3.
2. Resolve one requested task, scope, dependencies, referenced specifications and test IDs. State proposed files and acceptance criteria. A read-only review request is not permission to code. Proposed tasks need explicit approval.
3. Implement only the approved task within scope. Preserve architecture and contracts; ask before material scope expansion.
4. Run relevant tests. Report commands, host, exit codes, counts, skips and artifacts; distinguish mocked tests, CPU, real GPU and untested. Never fabricate metrics or assume a provider list proves GPU work.
5. Update task evidence, STATUS and TRACEABILITY consistently; append decision updates only with evidence and approval. Mark `READY_FOR_REVIEW`, not accepted, until owner review. Report changed files, requirement/spec/test mapping, failures, limitations and recommended next task. Stop.

## Global guardrails
No driver/global Python installation, paid API, Azure service, unapproved network/runtime/model downloads, destructive Git operations, commits or pushes without permission. Edge online use is opt-in. Never mix ORT distributions or bypass dependency checks. Keep CPU independently usable, V3 untouched, GUI responsive, worker events structured, and personal lessons/models/venvs/cache/output/logs out of Git. No silent fallback, schema edits, unrelated refactors, services or databases. See linked sources for detailed rules.
