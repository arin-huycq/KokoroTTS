# Start here — V4 agent documentation migration

This package replaces agent/design documentation only, based on the existing develop/v4 snapshot `e1e3a786a4d875dca70b18cda9b537875e245936`. It is not a new project or a release. No code, schema, dependency file, personal lesson or runtime is included.

1. From your existing checkout, run `git branch --show-current`, `git status --short`, `git rev-parse HEAD`. Work only on `develop/v4`; do not reset or recreate branches. If HEAD differs from the snapshot, review/merge instead of blindly overwriting newer docs. Preserve uncommitted work.
2. Extract at repository root, merging `AGENTS.md`, `START_HERE_V4.md` and `docs/`. Review `git diff --stat` and `git diff` plus new files. No source files need to be removed. The old `docs/TEST_PLAN.md` is a compatibility pointer; old backlog and original test plan remain in docs/history/.
3. Read AGENTS.md, docs/STATUS.md, docs/TASKS.md, docs/specifications/SPEC-003_setup.md, docs/tasks/V4-011.md, docs/TRACEABILITY.md in that order for a technical learning walkthrough. Then inspect actual setup code. Read docs/ARCHITECTURE.md for the setup versus runtime call flows.
4. Open the repo in your Coding Agent. First prompt: `Review V4-011 according to AGENTS.md. Read only. Report resolved document references, code call flow, gaps, proposed files and acceptance criteria. Do not edit or install anything.` After review, explicitly approve implementation with `Implement only V4-011 according to AGENTS.md.`
5. Review actual tests and diffs before accepting the task or committing. Do not replay V4-001 or all historical tasks. Do not overwrite the V3 branch. No need to upload these documents to the English learning Project Sources.

## How to read the document set
AGENTS routes tasks and defines global guardrails; TASKS is the index; a task resolves requirement IDs, feature behavior, architecture and test IDs; TRACEABILITY connects them to source; STATUS separates historical evidence from approved work. The links are instructions for an agent to follow, not executable workflow enforcement. CI and tests remain necessary.
