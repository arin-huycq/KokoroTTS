"""Build a local source candidate from V4 code and the two repository samples."""

import hashlib
import os
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "Run_V4.bat", "pyproject.toml", "lesson_schema.json",
    "lessons/W01-D01_SAMPLE.json", "lessons/W01-D02_SAMPLE.json",
    "requirements/cpu-win-py312.lock.txt", "requirements/edge-optional.txt",
    "scripts/setup_v4.py", "scripts/cuda_setup.py", "requirements/cuda11-win-py312.txt", "scripts/benchmark_v4.py", "scripts/benchmark_metrics.py",
    "docs/SETUP_V4.md", "docs/HARDWARE_COMPATIBILITY.md", "docs/RELEASE_CANDIDATE.md",
)


def build(root: Path) -> Path:
    version = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    name = f"gym-listening-{version}-windows-source"
    directory = root / "dist"
    directory.mkdir(exist_ok=True)
    dest = directory / (name + ".zip")
    members = [root / p for p in FILES]
    members.extend((root / "src/gym_listening").rglob("*.py"))
    with NamedTemporaryFile(dir=directory, suffix=".part", delete=False) as temp:
        staged = Path(temp.name)
    try:
        with ZipFile(staged, "w") as archive:
            for path in sorted(members):
                if path.resolve() != path:
                    raise ValueError(f"Unexpected link in release inputs: {path.name}")
                entry = ZipInfo(name + "/" + path.relative_to(root).as_posix())
                archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
        with ZipFile(staged) as archive:
            if archive.testzip() is not None:
                raise ValueError("Candidate archive failed CRC validation")
        os.replace(staged, dest)
    finally:
        staged.unlink(missing_ok=True)
    return dest


if __name__ == "__main__":
    path = build(ROOT)
    print(path)
    print("SHA-256:", hashlib.sha256(path.read_bytes()).hexdigest())
