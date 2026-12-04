"""Reproduce T12 using real CPU workers, private temporary cache and media."""

import argparse
import ast
import hashlib
import json
import os
import platform
import queue
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path

from benchmark_metrics import GpuMonitor, ProcessMeter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gym_listening.domain.resources import CpuResources
from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry
from gym_listening.infrastructure.storage.assets import MODEL, VOICES


def fixture():
    components = ("search page", "email service", "settings panel", "cache manager", "export tool",
                  "login screen", "payment form", "test runner", "file browser", "event handler",
                  "update service", "report builder", "task scheduler", "media player", "storage adapter",
                  "input parser", "session manager", "preview window", "message queue", "audio encoder")
    lines = (
        "Could you check the {} before we start reviewing the next release together?",
        "I checked the {} this morning and wrote down the steps for the team.",
        "Which test would tell us whether the {} handles an empty response correctly?",
        "I will add a small example for the {} and run it again.",
        "Please show me how the {} behaves when the connection closes during a request.",
        "The {} keeps the previous result until the new request has completed successfully.",
        "Can we verify that the {} reports a clear error when the file is missing?",
        "Yes, the {} now includes that case in the tests we run every morning.",
        "Before we finish, please explain the change to the {} in the release notes.",
        "I will update the notes for the {} and ask someone to review them.",
    )
    turns = [dict(scene=part, speaker=("A", "B")[i % 2], en=line.format(part),
                  vi=f"Kiểm thử {part}, lượt {i + 1}.")
             for part in components for i, line in enumerate(lines)]
    return dict(schema_version=1, lesson_id="W00-D00", title="Synthetic release benchmark",
                mode="FULL", target_minutes=[20, 30], voices={"A": "am_fenrir", "B": "am_michael"}, turns=turns)


def validate(directory, ffmpeg, turns):
    base = "W00-D00_Gym_FULL"
    suffixes = (".mp3", ".mp4", "_EN.srt", "_VI.srt", "_Bilingual.srt",
                "_Transcript_EN.txt", "_Translation_VI.txt")
    if {p.name for p in directory.iterdir() if p.stat().st_size} != {base + s for s in suffixes}:
        raise ValueError("Unexpected or empty output files")
    for suffix in suffixes[2:5]:
        if (directory / (base + suffix)).read_text(encoding="utf-8").count(" --> ") != turns:
            raise ValueError("Incomplete subtitle track")
    for ext in (".mp3", ".mp4"):
        cmd = [ffmpeg, "-nostdin", "-v", "error", "-xerror", "-i", directory / (base + ext)]
        if ext == ".mp4":
            cmd += ["-map", "0:v:0", "-map", "0:a:0"]
        subprocess.run(cmd + ["-f", "null", "-"], check=True, stdout=subprocess.DEVNULL)
    for index in range(3):
        data = subprocess.check_output([ffmpeg, "-v", "error", "-i", directory / (base + ".mp4"),
                                        "-map", f"0:s:{index}", "-f", "srt", "-"])
        if data.count(b" --> ") != turns:
            raise ValueError("Incomplete embedded subtitle track")


def measure(registry, lesson, threads, turns, ffmpeg, window, source):
    inbox = queue.Queue()
    gpu = GpuMonitor()
    meters = []
    started = time.perf_counter()
    job = registry.start(lesson=lesson, resources=CpuResources(inference_threads=threads))
    def reader():
        try:
            for event in job.events():
                inbox.put(event)
        except Exception as exc:
            inbox.put(dict(type="failed", message=str(exc)))

    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    last_tick = started
    next_parse = started
    tick_gaps = []
    parses = []
    try:
        while True:
            now = time.perf_counter()
            if now - last_tick >= 0.05:
                tick_gaps.append(now - last_tick)
                window.update()
                last_tick = now
                for meter in meters:
                    meter.sample()
            if now >= next_parse:
                before = time.perf_counter()
                ast.parse(source)
                parses.append(time.perf_counter() - before)
                next_parse = now + 1
            try:
                event = inbox.get(timeout=0.025)
            except queue.Empty:
                continue
            kind = event["type"]
            if kind in ("started", "encoding"):
                meters.append(ProcessMeter(event["pid"]))
            elif kind == "loading_model":
                loading = event["clock"]
            elif kind == "session":
                session = event
            elif kind == "progress":
                if event["percent"] == 0:
                    first = event["clock"]
                elif event["percent"] == 90:
                    encoding = event["clock"]
                elif event["percent"] == 100:
                    published = event["clock"]
            elif kind in ("failed", "cancelled"):
                raise RuntimeError(event)
            elif kind == "completed":
                break
        wall = time.perf_counter() - started
        if event["cache_hits"] or len(meters) != 3 or session["providers"] != ["CPUExecutionProvider"]:
            raise ValueError("Invalid cache, FFmpeg child count or session provider")
        for meter in meters:
            meter.sample()
        worker, *children = meters
        out = dict(threads=threads, ffmpeg_threads=CpuResources().ffmpeg_threads, cache_hits=event["cache_hits"],
                   load=session["clock"] - loading, synthesis_stage=encoding - first,
                   encode_stage=published - encoding, wall=wall, audio=event["seconds"],
                   rtf=wall / event["seconds"], worker_cpu_s=worker.cpu,
                   worker_avg_cpu=100 * worker.cpu / wall / os.cpu_count(), worker_peak_cpu=worker.peak_cpu,
                   worker_peak_mib=worker.peak_mib, ffmpeg_cpu_s=sum(c.cpu for c in children),
                   ffmpeg_peak_cpu=max(c.peak_cpu for c in children),
                   ffmpeg_peak_mib=max(c.peak_mib for c in children),
                   max_pump_gap_ms=max(tick_gaps) * 1000, median_parse_ms=statistics.median(parses) * 1000)
    finally:
        job.cancel()
        thread.join()
        for meter in meters:
            meter.close()
        gpu_stats = gpu.close()
    validate(Path(event["directory"]), ffmpeg, turns)
    return dict(out, gpu_device_wide=gpu_stats)


def summarize(runs):
    """Median and observed bounds per profile, retaining raw runs separately."""
    fields = ("load", "synthesis_stage", "encode_stage", "wall", "audio", "rtf",
              "worker_avg_cpu", "worker_peak_cpu", "worker_peak_mib", "ffmpeg_cpu_s",
              "ffmpeg_peak_cpu", "ffmpeg_peak_mib", "max_pump_gap_ms", "median_parse_ms")
    summary = {}
    for threads in sorted({row["threads"] for row in runs}, reverse=True):
        rows = [row for row in runs if row["threads"] == threads]
        summary[threads] = {}
        for field in fields:
            values = [row[field] for row in rows]
            summary[threads][field] = dict(median=statistics.median(values), minimum=min(values),
                                           maximum=max(values))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--summary", type=Path, help="Summarize a saved JSON run without launching workers")
    args = parser.parse_args()
    if args.summary:
        print(json.dumps(summarize(json.loads(args.summary.read_text(encoding="utf-8"))["runs"]), indent=2))
        return
    if args.repeats < 1:
        parser.error("repeats must be positive")
    registry = CpuRegistry(ROOT)
    if not registry.python.is_file():
        parser.error("Run scripts/setup_v4.py --install first")
    folder = ROOT / "v4_data/benchmarks"
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / f"cpu-{time.time_ns()}.json"
    probe = registry.probe("cpu")
    if not probe.available:
        raise RuntimeError(probe.reason)
    ffmpeg = subprocess.check_output([registry.python, "-I", "-B", "-c",
        "import imageio_ffmpeg as f;print(f.get_ffmpeg_exe())"], text=True).strip()
    default = CpuResources().inference_threads
    limited = max(1, default // 2)
    configs = list(dict.fromkeys((default, limited)))
    data = json.dumps(fixture(), ensure_ascii=False).encode("utf-8")
    result = dict(probe=registry.last_probe, platform=platform.platform(), python=sys.version,
                  model_sha256=MODEL.sha256, voices_sha256=VOICES.sha256,
                  ffmpeg=subprocess.check_output([ffmpeg, "-version"], text=True).splitlines()[0],
                  fixture_sha256=hashlib.sha256(data).hexdigest(), runs=[])
    source = (ROOT / "src/gym_listening/application/generation.py").read_text(encoding="utf-8")
    window = tk.Tk()
    window.withdraw()
    print(f"Results: {report}", flush=True)
    try:
        for index in range(args.repeats):
            for threads in (configs if index % 2 == 0 else reversed(configs)):
                with tempfile.TemporaryDirectory(prefix="gym-t12-") as tmp:
                    root = Path(tmp)
                    path = root / "lesson.json"
                    path.write_bytes(data)
                    isolated = CpuRegistry(root, python=registry.python, assets=registry.assets)
                    print(f"Starting repeat {index+1}, intra-op {threads}", flush=True)
                    row = measure(isolated, path, threads, 200, ffmpeg, window, source)
                    result["runs"].append(dict(repeat=index+1, **row))
                    pending = report.with_suffix(".part")
                    pending.write_text(json.dumps(result, indent=2), encoding="utf-8")
                    pending.replace(report)
                    print(json.dumps(row), flush=True)
    finally:
        window.destroy()


if __name__ == "__main__":
    main()
