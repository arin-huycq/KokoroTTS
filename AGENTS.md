# AGENTS.md — Gym Listening Generator V4

## Scope
V4 is a Windows desktop local TTS application, not a web service. Preserve V3 on its confirmed branch `feature/gpu-acceleration`. Read the files below before editing; implement only the requested task ID. Historical design evidence (not a verified current Git baseline): KokoroTTS-main.zip commit d6f339780cc52962a6fefba488609b1b379a5c43 plus the separately delivered V3 dependency patch (local application launch confirmed; clean install not confirmed).

## Git baseline and working branch
- Repository: https://github.com/arin-huycq/KokoroTTS
- V3 reference branch (user confirmed): `feature/gpu-acceleration`. Remote reference: `origin/feature/gpu-acceleration`.
- V4 working branch: `develop/v4` (proposed; verify with the user if a different branch is already in use).
- Before editing, inspect `git status --short`, `git branch --show-current` and `git branch -a`. Resolve the V3 reference with `git rev-parse --verify origin/feature/gpu-acceleration` (or the local V3 branch when offline); record the exact commit and which ref was used. Do not assume that the old ZIP commit is the current branch tip. If remote information is stale or the ref is missing, report it; obtain approval before fetching if needed. Compare source using `git show <verified-ref>:<path>` or `git diff <verified-ref> HEAD` without switching to or modifying V3. Stop before edits if the working branch is V3 or the intended V4 branch is unclear. Never create `release/v3` merely because older documentation mentioned it.

## Required reading
- docs/REQUIREMENTS.md: behavior and acceptance criteria
- docs/ARCHITECTURE.md: package boundaries and job lifecycle
- docs/HARDWARE_COMPATIBILITY.md: runtime isolation and provider verification
- docs/JSON_CONTRACT.md and existing lesson_schema.json: immutable v1 lesson contract
- docs/CONVENTIONS.md: implementation rules
- docs/TEST_PLAN.md: verification
- docs/DECISIONS.md and docs/TASKS.md: decisions and sequence

## Rules
- No hard-coded GPU vendor, user path, or assumption that all machines have a GPU. Windows x64, Python 3.12 initial target. CPU path must remain usable without GPU packages.
- Do not install drivers, modify global Python, overwrite V3 .venv, silently download/install runtimes, or use paid APIs. Edge TTS explicitly opt-in; no Azure.
- Do not install competing ONNX Runtime distributions in the same environment. Check Kokoro package metadata and supported session injection before changing dependencies; do not hide pip conflicts with --no-deps.
- No silent CPU fallback or claims of GPU usage based solely on available providers. Log requested and actual execution, profile node placement for acceptance.
- Preserve audio/subtitle formats and schema v1, local model reuse, cache and cancellation behavior. Never fabricate audio or benchmark results.
- Keep GUI responsive; worker processes communicate structured events; UI changes only on Tk main thread. No GPU initialization on UI thread.
- Never commit models, venvs, personal lesson files, cache, generated audio or logs. Review staged files before commit. No push or destructive git commands unless requested.
- No new web server/database/microservices. Prefer standard library and small modules. No unrelated refactors.

## Task workflow
1. Inspect current branch and actual files; compare with baseline and note differences. Stop before overwriting uncommitted changes.
2. State proposed file changes and task acceptance criteria; implement only current task.
3. Run applicable tests; distinguish mocked, local CPU, real GPU and untested results.
4. Report changed files, commands, test outcomes, limitations, and next task. Update docs/TASKS.md and DECISIONS.md only with evidence. Do not mark GPU supported until tested.
