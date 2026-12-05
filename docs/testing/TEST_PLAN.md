# Test plan — V4 verification contract

| ID | Test | Acceptance |
|---|---|---|
| T01 | Schema and V3 samples | Both current repo samples accepted, invalid speaker/speed/pause/version rejected |
| T02 | Pure logic, fake engine | Voice mapping, clamping, PCM validation, cue timings, progress, unique paths |
| T03 | Cache/config | Hit, miss, corrupt entry, atomic save, invalid config, clear idle |
| T04 | Media integration | FFmpeg actual MP3/MP4/WAV, 3 subtitle streams, 2 transcripts; no unselected files; Unicode paths |
| T05 | CPU real inference | Fresh Windows x64 env, pip check, actual Kokoro both voices, no network after setup |
| T06 | DirectML | DML options, actual GPU node profiling, selected adapter evidence, nonempty valid audio |
| T07 | CUDA | Compatible DLLs/kernel, actual GPU node profiling, audio and errors |
| T08 | Fallback | Missing packages/driver, probe failure, explicit GPU choice never silently CPU; CPU mode works |
| T09 | Cancellation | During synthesis and FFmpeg, clean child process teardown, no final partial folder, reusable cache |
| T10 | GUI/config | Responsive UI, Save/restore, preview, browse/refresh, disable concurrent jobs |
| T11 | Clean install | Fresh clone on Windows 10/11 where available, CPU-only first, no hard-coded paths, no V3 changes |
| T12 | ~200-turn benchmark | Same lesson/settings/model, cold-cache, compare each phase and resource use, valid output |

Benchmark protocol: record OS, CPU, GPU(s), driver, RAM, runtime/package/model versions, selected adapter and actual graph placement. Use same lesson, voices, rate, formats, power conditions. Disable cache or separate empty cache for every timed run; verify zero hits, warmup excluded and labeled separately, run three repeats when feasible. Report median and range of model load, synthesis, encoding, total wall time, audio duration and real-time factor (wall/audio), peak/average CPU with definition, peak RAM and GPU/VRAM if available. No guessed GPU stats. Compare CPU default, CPU limited, DirectML, CUDA only if each verified. Track FFmpeg separately (CPU libx264 initially). Check responsiveness with normal development workload, not a claim of zero lag. GPU benefit target: lower CPU contention with acceptable output/time; no fixed speedup before measurement. Test matrices for AMD/Intel/NVIDIA/CPU only remain pending where hardware is unavailable. Record skipped tests and reason; mock tests never count as hardware tests.


## Additional acceptance checks (proposed)
| ID | Scenario | Acceptance |
|---|---|---|
| T13 | Setup orchestration | Read-only plan; explicit consent; CPU-only; CUDA dispatch; no DML install; invalid/cancelled options and isolated failure; repeat install |
| T14 | Runtime naming refactor | Existing CLI, GUI and setup dispatch preserved; all applicable runtime/worker tests pass; no path or provider changes |
| T15 | Release package | Manifest entries exist, allowlist excludes personal assets, archive reproducible, fresh extraction instructions match executable scripts |

See [TEST_CASES](TEST_CASES.md) for source test mapping and [STATUS](../STATUS.md) for evidence. A test ID is not evidence that the test ran.
