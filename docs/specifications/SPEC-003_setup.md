# SPEC-003 — Setup, assets and diagnostics

Requirements: FR09, FR03, FR11  
Architecture: ARCH-06, ARCH-03, ARCH-05  
Tests: T05, T07, T11, T13  
Tasks: [V4-001](../tasks/V4-001.md), [V4-006](../tasks/V4-006.md), [V4-009](../tasks/V4-009.md), [V4-011](../tasks/V4-011.md), [V4-012](../tasks/V4-012.md)

## Contract and behavior
Current CLI: no mode flag displays a plan; `--install` creates or repairs the selected environment, `--verify` verifies without installing. CPU is default. `--profile cuda` calls the CUDA installer only; it does not create CPU. DirectML fails with a blocker. Validate Windows x64/Python 3.12, verify model pair, reuse existing read-only assets or download missing official assets only with explicit consent. Verify SHA-256 and size, stage and publish safely. Check environment isolation, dependency consistency, actual inference and actionable errors. Optional Edge dependency is CPU-only and opt-in. No global driver installation. See [current setup commands](../SETUP_V4.md).

### Proposed change — V4-011 (owner approval required)
Provide a single `Setup_V4.bat` entry point; keep existing CLI. Detect candidate hardware without treating it as proof of compatibility. Present CPU-only and eligible CUDA options; recommend CPU first and explain blocked DirectML. Display exact plan including network and assets, ask for explicit consent before mutation. If CPU+CUDA is chosen, independently install and verify CPU then CUDA; CPU success must survive CUDA failure. A CPU-only choice must never install GPU packages. Cancel before consent makes no changes. Repeated setup reuses healthy assets and environments; explain missing Python, driver incompatibility, failed downloads and probe failures, with retry or CPU-only recovery. Report each runtime's result independently; never report overall success for an unverified selected runtime. The installer may use a console menu initially; a GUI installer is not required. Final state: user can run verified profiles via Run_V4.bat; unsuccessful profiles stay unavailable. These are proposed acceptance details, not current implementation.

## Proposed installer scenarios and acceptance examples

| Scenario | Given / When | Expected outcome |
|---|---|---|
| SETUP-01 | Valid Windows x64 and Python 3.12; CPU-only selected and confirmed | Only CPU setup runs; CPU probe passes before success |
| SETUP-02 | Compatible NVIDIA candidate; CPU+CUDA selected and confirmed | CPU and CUDA installed and verified separately; same verified model pair reused |
| SETUP-03 | No usable GPU or DirectML-only candidate | CPU remains available; blocked profiles explained; no unsupported GPU install |
| SETUP-04 | User previews plan or declines consent | No environment creation, installation or download |
| SETUP-05 | Python missing or wrong architecture/version | Actionable prerequisite error; no automatic global install |
| SETUP-06 | Models missing and download declined | No download; explain how to supply verified assets |
| SETUP-07 | Asset hash mismatch or network failure | No unverified asset publication; explain recovery without overwriting read-only V3 assets |
| SETUP-08 | CPU succeeds; CUDA install or probe fails | Preserve verified CPU; report CUDA failure and non-success for the requested CUDA profile |
| SETUP-09 | Healthy CPU/CUDA installations already exist | Reuse or verify existing installations; no unnecessary asset downloads |
| SETUP-10 | Explicit CUDA selection; driver or library mismatch | Visible failure; no automatic driver update or hidden CPU substitution |

These scenario IDs are local to SPEC-003 and map to T13 plus T05/T07/T11 for actual Windows execution. They are proposed behavior, not existing tests.

## Verification and boundaries
Read [requirements](../REQUIREMENTS.md), [architecture](../ARCHITECTURE.md), [test cases](../testing/TEST_CASES.md) and [status](../STATUS.md) for evidence. This contract consolidates original design; it does not certify current behavior. Proposed changes are explicitly marked. Preserve global rules in [AGENTS](../../AGENTS.md).
