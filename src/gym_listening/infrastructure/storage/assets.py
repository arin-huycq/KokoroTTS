"""Pinned Kokoro model-files-v1.1 release assets, verified before use."""

import hashlib
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen


RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"


@dataclass(frozen=True)
class Asset:
    name: str
    size: int
    sha256: str

    def verify(self, path: Path) -> str:
        if path.stat().st_size != self.size:
            raise ValueError(f"Incorrect size for {path}; expected {self.size} bytes")
        with path.open("rb") as stream:
            actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != self.sha256:
            raise ValueError(f"SHA-256 mismatch for {path}; expected {self.sha256}, got {actual}")
        return actual


# GitHub release API: /repos/thewh1teagle/kokoro-onnx/releases/tags/model-files-v1.1
MODEL = Asset("kokoro-v1.0.onnx", 325505369, "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a")
VOICES = Asset("voices-v1.0.bin", 28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d")
ASSETS = (MODEL, VOICES)


def asset_directory(root: Path) -> Path:
    managed = root / "v4_data" / "models"
    if all((managed / item.name).is_file() for item in ASSETS):
        return managed
    return root


def prepare_assets(root: Path, source: Path | None, download: bool) -> Path:
    directory = source or asset_directory(root)
    missing = [item for item in ASSETS if not (directory / item.name).is_file()]
    for item in ASSETS:
        if item not in missing:
            item.verify(directory / item.name)
    if not missing:
        return directory
    if source is not None or not download:
        raise FileNotFoundError(f"Missing {missing[0].name} in {directory}. Supply --assets DIR "
                                "or use --install --download-assets with no --assets argument.")
    managed = root / "v4_data" / "models"
    managed.mkdir(parents=True, exist_ok=True)
    for item in ASSETS:
        target = managed / item.name
        if target.exists():
            item.verify(target)
            continue
        temp = NamedTemporaryFile(dir=managed, suffix=".part", delete=False)
        try:
            with temp:
                stream = (urlopen(RELEASE + item.name, timeout=60) if item in missing
                          else (directory / item.name).open("rb"))
                with stream:
                    shutil.copyfileobj(stream, temp, length=1024 * 1024)
            item.verify(Path(temp.name))
            os.replace(temp.name, target)
        finally:
            Path(temp.name).unlink(missing_ok=True)
    return managed
