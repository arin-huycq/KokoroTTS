# Historical V4 task record (read-only snapshot)

Source: develop/v4 archive e1e3a786a4d875dca70b18cda9b537875e245936. Original TASKS.md follows verbatim. Historical statements may be superseded; use current TASKS.md and STATUS.md for current scope.

# V4 implementation backlog

All tasks pending except design draft delivered. Execute one task per agent request, with review gates.

| ID | Task | Dependencies | Done criteria |
|---|---|---|---|
| V4-001 | Foundation: inspect branch, create src package skeleton, pyproject, tests, V4-only paths and ignore rules | None | Existing V3 untouched, import test succeeds, no GPU installs |
| V4-002 | Extract lesson validation, settings, domain models and ports | 001 | T01/T02 unit tests |
| V4-003 | Extract PCM/cache/media generation and preserve output | 002 | T02–T04, fake engine integration |
| V4-004 | CPU worker, runtime registry, bounded threads, cancellation | 003 | T05/T09 CPU real test, V3 parity |
| V4-005 | DirectML feasibility spike | 004 | Exact dependency metadata, clean env, real speech/profile evidence or documented blocker |
| V4-006 | CUDA feasibility spike | 004 | Same with CUDA DLL/kernel evidence or documented blocker |
| V4-007 | Runtime selection, fallback and diagnostics | 005/006 outcomes | T06–T08 for available runtime profiles |
| V4-008 | Desktop UI and config migration | 007 | T10, all V3 functions preserved |
| V4-009 | Setup per profile, model integrity, optional Edge | 007/008 | T11, explicit opt-in; lock tested environments |
| V4-010 | Benchmark and release candidate | 009 | T12 + regression; limitations documented; user approves release |

First prompt for Codex/Claude Code:
> Read AGENTS.md and its referenced docs. Inspect git status and current source. Implement only V4-001 on the V4 branch: package skeleton, pyproject, minimal import test, separate V4 runtime/config/cache/output paths, targeted .gitignore additions. Do not delete or modify V3 scripts, install GPU dependencies, change lesson_schema.json, commit or push. Run tests and report exact changed files, results and blockers. If the current branch is not the intended V4 branch, stop and report before editing.

Next task requires user review of V4-001. Do not execute the entire backlog in one prompt.

## Local implementation record

- V4-001 foundation implemented. The three package/path regression tests pass.
- V4-002 implemented on develop/v4. Python 3.12 with PYTHONPATH=src and
  python -B -S -m unittest discover -s tests -v passed all 12 tests.
  T01 covers both tracked V3 samples and invalid inputs. T02 coverage here
  is voice selection, speed, pause, text preparation and a fake speech port.
  PCM, cue timing, progress and unique output paths remain for V4-003.
  Runtime probes and real speech inference have not been exercised.

- V4-003 implemented. On Windows with Python 3.12.10, set PYTHONPATH to src
  and GYM_TEST_FFMPEG to the existing FFmpeg 9.0.2 executable, then run
  python -B -S -m unittest discover -s tests -v. All 18 tests passed, none skipped.
  T02 covers PCM validation, cue timing, progress and colliding output names.
  T03 cache cases cover cold/warm reads, corrupt data, failed replacement,
  runtime identity separation and clearing the cache while idle.
  T04 encoded and inspected real media on a Unicode path with fixture samples,
  including MP4-only output and extraction of all three mov_text tracks.
  Real TTS inference, worker lifecycle and settings persistence remain untested here.

- V4-004 CPU worker implemented. The launcher expects the dedicated runtime at
  .venv_v4_cpu/Scripts/python.exe. To verify with an existing CPU environment
  explicitly, run from the repository root in PowerShell:

      $env:PYTHONPATH = (Resolve-Path src).Path
      $cpu = (Resolve-Path .venv/Scripts/python.exe).Path
      py -3.12 -B -m gym_listening.main --probe --cpu-python $cpu

  Use --lesson PATH in place of --probe to generate. Ctrl+C requests cancellation;
  an ongoing native synthesis call may finish its turn. The worker reports progress,
  actual session providers, resource settings and the terminal outcome as JSON Lines.
  For integration tests set GYM_TEST_CPU_PYTHON to the absolute CPU executable,
  GYM_TEST_ASSETS to the model/voices directory and GYM_TEST_FFMPEG to FFmpeg.
  Run python -B -S -m unittest discover -s tests -v with PYTHONPATH set to src.

  Windows local verification: 24 tests passed with no skips. Existing CPU runtime
  passed pip check. Both default voices produced 24 kHz mono speech. The CPU-only
  probe recorded 4750 CPU node executions. T09 verified synthesis cancellation,
  FFmpeg process exit, no partial publication, and two subsequent cache hits.
  Against V3, the two-turn fixture matched file names, WAV parameters/frame count
  and subtitle/transcript bytes. Fresh-environment T05 remains open per the
  explicit instruction to test using existing packages only.

- V4-005 feasibility review complete with a documented dependency blocker.
  The Windows CPython 3.12 pip dry-run selected both onnxruntime 1.32.0 and
  onnxruntime-directml 1.24.4 for kokoro-onnx 0.6.1. T06 remains untested.
  See HARDWARE_COMPATIBILITY.md for metadata, reproduction and reopening criteria.

- V4-006 feasibility review complete with documented packaging and driver
  blockers. Kokoro 0.6.1 with its gpu extra selected CPU ORT alone on Windows
  AMD64. An explicit GPU request selected both ORT distributions. T07 remains
  untested. See HARDWARE_COMPATIBILITY.md for the two plans and host evidence.

- V4-007 implemented. With the existing CPU environment and FFmpeg explicitly
  supplied, all 29 tests passed, none skipped. Real CLI diagnostics reported
  CPU-only placement (4750 probe node executions). Auto generated seven default
  output files for a fresh one-turn fixture. Both explicit GPU requests returned
  exit code 1 before worker launch. T08 includes missing CPU interpreter and
  simulated probe failure/cancellation. T06/T07 remain untested on GPU.

- V4-008 desktop UI and settings migration implemented. Open Run_V4.bat or
  run python -m gym_listening.main --gui with PYTHONPATH=src. The default
  worker is .venv_v4_cpu/Scripts/python.exe. Worker Python… selects an
  existing trusted CPU interpreter for this session. --cpu-python also works.
  On first use the desktop reads the local V3 config.json. Save settings
  writes atomically to v4_data/config/config.json. On subsequent starts this
  V4 file takes precedence. Malformed settings produce a visible warning.
  Selecting Edge TTS requires a new confirmation before sending English text.

  Windows/Python 3.12.10, Tk 8.6: all 36 tests passed, none skipped. Set
  GYM_TEST_DESKTOP=1 in addition to the V4-004 integration variables, then
  run python -B -S -m unittest discover -s tests -v. T10 exercised a hidden
  Tk window, browse/refresh, save/restore, malformed input, blocked concurrent
  jobs, cancellation, output opening and both CPU previews. WAV generation
  was real (mono PCM16 at 24000 Hz). Playback, file dialogs and Explorer were
  mocked. Edge consent and missing-package handling passed; online synthesis
  was not run. Setup, clean installation and asset verification remain V4-009.

- V4-009 implemented. See [Windows setup](SETUP_V4.md). A fresh Windows 10
  x64 build 19045 CPython 3.12.10 environment passed pip check, local FFmpeg
  verification and uncached speech for both default voices. The launcher's
  default interpreter passed a network-restricted CPU probe (4750 CPU node
  executions, 43744 Fenrir frames and 51712 Michael frames at 24 kHz).
  An independent local clone of develop/v4 with the uncommitted V4 source
  overlaid passed fresh install, repeat install and offline verification using
  the original assets read-only. CPU requirements contain 14 pinned packages.
  All 42 tests passed with the new CPU runtime. Partial/corrupt asset download
  cases used fixtures; the official model pair was reused and hash-verified.
  Edge 7.4.2 was resolver-tested only. Windows 11 and GPU installs remain untested.

V4-006 follow-up: local CUDA 11 profile passed both voices on GTX 1660 Ti with driver 512.78. ORT measured 4392 CUDA and 458 CPU executions. Generate wrote a one-turn WAV with zero cache hits.
