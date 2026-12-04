"""V4 installation-relative paths. Resolving paths creates no files."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class V4Paths:
    cpu_runtime: Path
    dml_runtime: Path
    cuda_runtime: Path
    config: Path
    cache: Path
    output: Path

    @classmethod
    def from_install_root(cls, root: Path) -> "V4Paths":
        """Use the absolute application root supplied by the launcher."""
        if not root.is_absolute():
            raise ValueError("The installation root must be absolute")
        data = root / "v4_data"
        return cls(
            cpu_runtime=root / ".venv_v4_cpu",
            dml_runtime=root / ".venv_v4_dml",
            cuda_runtime=root / ".venv_v4_cuda",
            config=data / "config" / "config.json",
            cache=data / "cache",
            output=data / "output",
        )
