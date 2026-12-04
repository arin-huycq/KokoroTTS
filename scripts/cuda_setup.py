"""Build the project-local Kokoro CUDA packaging variant from exact upstream source."""

import hashlib
import io
import os
import struct
import sys
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen


SOURCE = ("https://files.pythonhosted.org/packages/6b/ef/b58dedba0a1417f16352352787fbcfc"
          "baa0b907e284c2ea3ebaf5541109a/kokoro_onnx-0.6.1.tar.gz")
SHA256 = "7bbdb66dd53775f71088a99999a9aefdad240740daf54cb09410d8bb1e294e35"
VARIANT = "0.6.1+v4.cuda11"


def install_cuda(root, install):
    from setup_v4 import check_env, run
    import platform

    if (os.name != "nt" or sys.version_info[:2] != (3, 12)
            or platform.machine().upper() != "AMD64" or struct.calcsize("P") != 8):
        raise ValueError("CUDA setup requires Windows x64 and Python 3.12")
    target = root / ".venv_v4_cuda"
    python = target / "Scripts/python.exe"
    if target.resolve() != target or python.resolve() != python:
        raise ValueError("Refusing redirected CUDA environment")
    if not python.is_file():
        if not install:
            raise FileNotFoundError(f"CUDA environment missing: {python}")
        if target.exists() and any(target.iterdir()) and not (target / ".v4-setup").is_file():
            raise ValueError(f"Unrecognized CUDA directory: {target}")
        target.mkdir(exist_ok=True)
        (target / ".v4-setup").touch()
        run(sys.executable, "-m", "venv", target)
    packages = check_env(python, target, ort="onnxruntime-gpu")
    pip = ("-m", "pip", "--isolated", "--require-virtualenv", "--disable-pip-version-check")
    if install:
        requirements = root / "requirements/cuda11-win-py312.txt"
        with tempfile.TemporaryDirectory() as folder:
            inputs = ["-r", requirements]
            if packages.get("kokoro-onnx") != VARIANT:
                with urlopen(SOURCE, timeout=60) as response:
                    data = response.read()
                if hashlib.sha256(data).hexdigest() != SHA256:
                    raise ValueError("Upstream Kokoro source checksum mismatch")
                with tarfile.open(fileobj=io.BytesIO(data)) as archive:
                    archive.extractall(folder, filter="data")
                src = Path(folder) / "kokoro_onnx-0.6.1"
                config = src / "pyproject.toml"
                text = config.read_text(encoding="utf-8")
                for old, new in [('version = "0.6.1"', f'version = "{VARIANT}"'),
                                 ('"onnxruntime>=1.20.1",', '"onnxruntime-gpu==1.20.1",')]:
                    if text.count(old) != 1:
                        raise ValueError("Unexpected upstream packaging metadata")
                    text = text.replace(old, new)
                config.write_text(text, encoding="utf-8")
                inputs.append(src)
            run(python, *pip, "install", "--index-url", "https://pypi.org/simple", *inputs)
    packages = check_env(python, target, ort="onnxruntime-gpu")
    if packages.get("kokoro-onnx") != VARIANT or packages.get("onnxruntime-gpu") != "1.20.1":
        raise ValueError("CUDA profile needs the local Kokoro variant and CUDA 11 ORT 1.20.1")
    run(python, *pip, "check")
    return python
