"""Explicit local setup and verification for Gym Listening Generator V4."""

import argparse
import json
import os
import platform
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from gym_listening.infrastructure.hardware.cpu_registry import CpuRegistry
from gym_listening.infrastructure.hardware.selection import GPU_BLOCKERS
from gym_listening.infrastructure.storage.assets import prepare_assets
from gym_listening.infrastructure.worker.cpu import generation_slot


CPU_LOCK = ROOT / "requirements/cpu-win-py312.lock.txt"
EDGE = ROOT / "requirements/edge-optional.txt"


def run(python, *args, capture=False):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("PIP_")}
    env["PIP_CONFIG_FILE"] = os.devnull
    result = subprocess.run([str(python), "-I", "-B", *map(str, args)], check=True,
                            stdout=subprocess.PIPE if capture else None, text=True, env=env)
    return result.stdout


def check_env(python, target, ort="onnxruntime"):
    # Check the actual interpreter, including the distributions before any pip mutation.
    inspect = """
import importlib.metadata as m, json, platform, sys
print(json.dumps(dict(prefix=sys.prefix, base=sys.base_prefix, arch=platform.machine(),
                      version=list(sys.version_info[:2]), packages={d.metadata['Name'].lower().replace('_','-'):d.version
                      for d in m.distributions()})))
"""
    info = json.loads(run(python, "-c", inspect, capture=True))
    if (Path(info["prefix"]).resolve() != target or Path(info["base"]).resolve() == target
            or info["arch"].upper() != "AMD64" or info["version"] != [3, 12]):
        raise ValueError("Expected an isolated Windows x64 CPython 3.12 interpreter in the V4 CPU directory")
    cfg = (target / "pyvenv.cfg").read_text(encoding="utf-8")
    if "include-system-site-packages = false" not in cfg.lower().splitlines():
        raise ValueError("V4 CPU environment must exclude system site-packages")
    competitors = [p for p in info["packages"] if (p == "onnxruntime" or p.startswith("onnxruntime-")) and p != ort]
    if competitors:
        raise ValueError(f"Competing ORT packages in worker environment: {competitors}")
    return info["packages"]


def locked_packages(with_edge):
    result = {}
    for path in ([CPU_LOCK, EDGE] if with_edge else [CPU_LOCK]):
        for line in path.read_text(encoding="utf-8").splitlines():
            if line and not line.startswith("#"):
                name, version = line.split("==")
                result[name.lower().replace("_", "-")] = version
    return result


def setup(root, source, install, download, with_edge):
    if sys.platform != "win32" or platform.machine().upper() != "AMD64" or struct.calcsize("P") != 8 or sys.version_info[:2] != (3, 12):
        raise ValueError("Run with Windows x64 Python 3.12")
    target = root / ".venv_v4_cpu"
    python = target / "Scripts/python.exe"
    if target.resolve() != target or python.resolve() != python:
        raise ValueError("Refusing redirected V4 environment or interpreter path")
    with generation_slot(root / "v4_data"):
        assets = prepare_assets(root, source, download)
        print(f"Verified release model and voice SHA-256 in {assets}", flush=True)
        if not python.is_file():
            if not install:
                raise FileNotFoundError(f"Missing {python}. Run --install to create the V4 CPU runtime.")
            marker = target / ".v4-setup"
            if target.exists() and any(target.iterdir()) and not marker.is_file():
                raise ValueError(f"Unrecognized nonempty runtime directory: {target}")
            target.mkdir(exist_ok=True)
            marker.touch()
            run(sys.executable, "-m", "venv", target)
        packages = check_env(python, target)
        pins = locked_packages(with_edge)
        mismatch = [name for name in pins if packages.get(name) != pins[name]]
        pip = ("-m", "pip", "--isolated", "--require-virtualenv", "--disable-pip-version-check")
        if install and "pip" not in packages:
            run(python, "-m", "ensurepip")
        repair = False
        if install and not mismatch:
            try:
                run(python, *pip, "check")
            except subprocess.CalledProcessError:
                repair = True
        if install and (mismatch or repair):
            args = ["install", "--only-binary=:all:", "--index-url", "https://pypi.org/simple", "-r", CPU_LOCK]
            if with_edge:
                args.extend(["-r", EDGE])
            run(python, *pip, *args)
            packages = check_env(python, target)
            mismatch = [name for name in pins if packages.get(name) != pins[name]]
        if mismatch:
            raise ValueError(f"Missing or incorrect versions: {', '.join(mismatch)}. Run --install.")
        run(python, *pip, "check")
        run(python, "-c", "import imageio_ffmpeg as f, subprocess; "
            "subprocess.run([f.get_ffmpeg_exe(),'-version'],check=True,stdout=subprocess.DEVNULL)")
        if with_edge:
            run(python, "-c", "import edge_tts; from importlib.metadata import version; "
                "assert callable(edge_tts.Communicate.save); print('Edge dependency verified:', version('edge-tts'))")
        registry = CpuRegistry(root, assets=assets)
        result = registry.probe("cpu")
        if not result.available:
            raise RuntimeError(result.reason)
        print(json.dumps(registry.last_probe), flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="Create/update the dedicated V4 CPU environment")
    mode.add_argument("--verify", action="store_true", help="Check an existing installation offline")
    parser.add_argument("--profile", choices=("cpu", "cuda", *GPU_BLOCKERS), default="cpu")
    parser.add_argument("--download-assets", action="store_true", help="Allow fetching missing official assets")
    parser.add_argument("--with-edge", action="store_true", help="Include optional Edge TTS dependency checks")
    parser.add_argument("--assets", type=Path, help="Read-only directory of existing official assets")
    args = parser.parse_args(argv)
    if args.profile in GPU_BLOCKERS:
        parser.exit(1, GPU_BLOCKERS[args.profile][1] + "\n")
    if args.download_assets and (not args.install or args.assets is not None):
        parser.error("--download-assets requires --install and is separate from --assets")
    if args.profile == "cuda":
        if args.with_edge:
            parser.error("Use the CPU environment for Edge TTS")
        if not (args.install or args.verify):
            print("CUDA runtime:", ROOT / ".venv_v4_cuda")
            return 0
        from cuda_setup import install_cuda
        try:
            with generation_slot(ROOT / "v4_data"):
                assets = prepare_assets(ROOT, args.assets.resolve() if args.assets else None, args.download_assets)
                install_cuda(ROOT, args.install)
                registry = CpuRegistry(ROOT, assets=assets, runtime="cuda")
                result = registry.probe("cuda")
                if not result.available:
                    raise RuntimeError(result.reason)
                print(json.dumps(registry.last_probe))
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
            parser.exit(1, f"CUDA setup failed: {exc}\n")
        return 0
    if not (args.install or args.verify):
        print("Plan only. CPU runtime:", ROOT / ".venv_v4_cpu")
        print("CPU requirements:", CPU_LOCK)
        if args.with_edge:
            print("Optional Edge requirements:", EDGE)
        print("Use --install to apply, or --verify to check offline.")
        return 0
    try:
        setup(ROOT, args.assets.resolve() if args.assets else None, args.install, args.download_assets, args.with_edge)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"V4 setup failed: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
