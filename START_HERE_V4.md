# V4 architecture starter — installation of documentation only

Extract AGENTS.md and docs/ into the root of the V4 branch of the existing repository. Keep V3 branch `feature/gpu-acceleration` unchanged. `develop/v4` is the proposed separate working branch. If docs or AGENTS.md already exist, review and merge instead of overwriting. This package has no Python implementation or dependencies and does not change the schema. No need to upload it to the English Project Sources.

1. Run `git status`, `git branch --show-current` and `git branch -a`. Confirm the V3 patch is committed to `feature/gpu-acceleration`; if not, review and commit explicitly before branching.
2. Verify the exact V3 commit with `git rev-parse --verify feature/gpu-acceleration` (or `origin/feature/gpu-acceleration` if using the remote-tracking ref). Confirm the working tree is clean and the intended baseline includes the patch. If `develop/v4` does not exist and you accept this branch name, create it with `git switch -c develop/v4 feature/gpu-acceleration` (use the verified remote-tracking ref instead if needed). If V4 already exists, inspect it and switch to it; never reset or recreate it automatically. Record the baseline SHA. Push only when ready. No additional V3 branch is needed.
3. Extract this package into repository root. Review git status/diff. Open repository in Coding Agent, use first prompt in docs/TASKS.md.
4. Review V4-001 and test report before moving to V4-002. GPU packages not installed until feasibility tasks.

Historical design based on actual KokoroTTS-main.zip plus V3_Dependency_Locking_Patch.zip and current lesson schema. V3 launch after patch confirmed by user; no clean install or V4 inference tested. All V4 runtime compatibility and speed claims require future real tests. No branch changes made remotely by this document.
