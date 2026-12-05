# Test case map

Existing names below were inspected in the uploaded source; proposed cases are not tests that already exist. For acceptance details see [TEST_PLAN](TEST_PLAN.md).

| ID | Scope | Source / command | Existing methods or proposed cases | Evidence boundary |
|---|---|---|---|---|
| T01 | Lesson schema and package baseline | `tests/test_lesson.py; tests/test_foundation.py` | test_both_repository_samples; test_invalid_lesson_fields; test_invalid_turn_fields; test_imports; test_v4_paths | Existing Windows record; pure regression |
| T02 | Speech/PCM/timeline | `tests/test_speech.py; tests/test_generation.py` | test_speed_pause_and_whitespace; test_role_order_and_engine_specific_voices; test_pcm_validation_and_clipping; test_timeline_progress_outputs_and_hits | Fake engine and unit tests |
| T03 | Cache and config | `tests/test_generation.py; tests/test_desktop.py` | test_corrupt_entry_regeneration_and_identity_separation; test_atomic_cache_failure_and_idle_clear; test_malformed_recovery_and_failed_atomic_save | Fixture and settings tests |
| T04 | Real FFmpeg output | `tests/test_generation.py` | test_real_ffmpeg_media | Real encoding using fixture PCM; not TTS |
| T05 | CPU inference | `tests/test_cpu_worker.py; scripts/setup_v4.py` | test_real_probe; --profile cpu --verify | Historical Windows CPU verification; requires assets and interpreter |
| T06 | DirectML | `No real test present` | Proposed real DML probe with adapter identity | Blocked |
| T07 | CUDA | `tests/test_runtime_selection.py; scripts/setup_v4.py` | test_cuda_requires_profiled_cuda_nodes; --profile cuda --verify | Mock selection plus recorded local real probe; fresh install not confirmed |
| T08 | Fallback | `tests/test_runtime_selection.py` | test_auto_probes_before_generation_and_explains_choice; test_failed_or_unverified_probe_prevents_generation; test_explicit_gpu_fails_before_worker_for_probe_and_generation | Selection tests; inspect changed code before rerun |
| T09 | Cancellation | `tests/test_cpu_worker.py; tests/test_generation.py` | test_cancel_synthesis_and_encoder_then_reuse; test_encoder_failure_or_cancel_never_publishes | Real CPU + fixture evidence |
| T10 | Desktop and preferences | `tests/test_desktop.py` | test_real_generation_and_previews; test_browse_refresh_save_and_invalid_input; test_migrate_and_restore_without_writing_v3; test_edge_declined_and_explicit_gpu | Hidden Tk and real speech reported; playback/dialogs mocked |
| T11 | Fresh setup | `tests/test_setup.py; scripts/setup_v4.py` | test_existing_assets_reused_without_network; test_partial_download_cleanup_and_retry; test_install_refuses_redirected_or_wrong_interpreter | Recorded Windows 10 CPU install; Windows 11 and fresh CUDA pending |
| T12 | Benchmark | `scripts/benchmark_v4.py; tests/test_benchmark.py` | test_fixture_is_valid_reproducible_and_cold_within_job | Fixture test not benchmark; CPU script only |
| T13 | Installer integration | `tests/test_setup.py (extend)` | Proposed dispatch, consent, plan, cancel, repeat, partial failure tests | Not implemented |
| T14 | Naming refactor | `tests/test_runtime_selection.py; tests/test_cpu_worker.py; tests/test_setup.py` | Proposed regression of imports and subprocess module paths | Not implemented |
| T15 | Release archive | `scripts/package_rc.py; tests/test_benchmark.py` | test_release_allowlist_and_repeatability; verify actual package extraction | Fixture test exists; missing manifest entry in snapshot |

## Execution recipes
From repository root in PowerShell:
```powershell
$env:PYTHONPATH = (Resolve-Path src).Path
py -3.12 -B -S -m unittest discover -s tests -v
```
For real CPU/FFmpeg/Tk integration set `GYM_TEST_CPU_PYTHON`, `GYM_TEST_ASSETS`, `GYM_TEST_FFMPEG` to verified absolute paths; `GYM_TEST_DESKTOP=1` enables desktop tests. Check actual test prerequisites and record skips. For GPU use setup verify commands from [SETUP_V4](../SETUP_V4.md), capture real node evidence; do not count mock tests as GPU proof. Do not install packages during a read-only review.
