"""Select a local runtime, probe it or generate a lesson."""

import argparse
import json
import signal
from pathlib import Path

from gym_listening.domain.resources import CpuResources
from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry
from gym_listening.infrastructure.hardware.inventory import host_inventory
from gym_listening.infrastructure.hardware.selection import PROFILES, RuntimeSelection


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--gui", action="store_true", help="Open the desktop application (default)")
    action.add_argument("--probe", action="store_true")
    action.add_argument("--diagnostics", action="store_true", help="Report all profiles and probe CPU")
    action.add_argument("--lesson", type=Path)
    parser.add_argument("--runtime", choices=PROFILES, help="Default: cpu. Auto probes eligible profiles.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--assets", type=Path)
    parser.add_argument("--cpu-python", type=Path, help="Explicit existing CPU environment for verification")
    defaults = CpuResources()
    parser.add_argument("--cpu-threads", type=int, default=None)
    parser.add_argument("--ffmpeg-threads", type=int, default=None)
    parser.add_argument("--normal-priority", action="store_true")
    args = parser.parse_args()
    if args.diagnostics and args.runtime is not None:
        parser.error("--diagnostics covers all profiles; use --probe --runtime for one profile")
    requested = "auto" if args.diagnostics else args.runtime or "cpu"
    try:
        cpu = CpuRegistry(args.root.resolve(), assets=args.assets, python=args.cpu_python)
        if args.gui or not (args.probe or args.diagnostics or args.lesson):
            import tkinter as tk
            from gym_listening.infrastructure.storage.lesson_json import load_lesson
            from gym_listening.infrastructure.storage.preferences import PreferencesStore
            from gym_listening.presentation.desktop import Desktop

            store = PreferencesStore(cpu.paths.config, cpu.root / "config.json")
            loaded = store.load()
            saved, _ = loaded
            limits = CpuResources(
                saved.resources.inference_threads if args.cpu_threads is None else args.cpu_threads,
                saved.resources.ffmpeg_threads if args.ffmpeg_threads is None else args.ffmpeg_threads,
                False if args.normal_priority else saved.resources.below_normal,
            )
            def choose_python(exe):
                nonlocal cpu
                cpu = CpuRegistry(cpu.root, assets=cpu.assets, python=exe)

            window = tk.Tk()
            Desktop(window, cpu.root / "lessons", store, lambda: RuntimeSelection(cpu), load_lesson,
                    runtime=args.runtime, resources=limits, choose_python=choose_python, loaded=loaded)
            window.mainloop()
            return 0
        resources = CpuResources(
            defaults.inference_threads if args.cpu_threads is None else args.cpu_threads,
            defaults.ffmpeg_threads if args.ffmpeg_threads is None else args.ffmpeg_threads,
            not args.normal_priority,
        )
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    selection = RuntimeSelection(cpu)

    def request_cancel(*_) -> None:
        if not selection.cancelled:
            selection.cancel()
            print(json.dumps({"type": "cancelling", "requested_runtime": requested}), flush=True)

    previous = signal.signal(signal.SIGINT, request_cancel)
    try:
        if args.diagnostics:
            print(json.dumps(host_inventory()), flush=True)
        for event in selection.events(requested, lesson=args.lesson, resources=resources):
            print(json.dumps(event), flush=True)
        return {"completed": 0, "cancelled": 2, "failed": 1}[event["type"]]
    finally:
        signal.signal(signal.SIGINT, previous)


if __name__ == "__main__":
    raise SystemExit(main())
