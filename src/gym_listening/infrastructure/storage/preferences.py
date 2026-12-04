"""Desktop preferences and read-only migration of the V3 render settings."""

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from tempfile import NamedTemporaryFile

from gym_listening.domain.resources import CpuResources
from gym_listening.domain.settings import Settings
from gym_listening.infrastructure.hardware.selection import PROFILES


@dataclass(frozen=True)
class Preferences:
    settings: Settings = field(default_factory=Settings)
    resources: CpuResources = field(default_factory=CpuResources)
    runtime: str = "cpu"

    def __post_init__(self):
        if self.runtime not in PROFILES:
            raise ValueError("Unknown runtime profile")


class PreferencesStore:
    def __init__(self, path: Path, legacy: Path):
        self.path = path
        self.legacy = legacy

    def load(self) -> tuple[Preferences, str]:
        source = self.path if self.path.exists() else self.legacy
        try:
            raw = json.loads(source.read_text(encoding="utf-8-sig"))
            if not isinstance(raw, dict):
                raise ValueError("Expected a JSON object")
            if source == self.legacy:
                values = {f.name: raw[f.name] for f in fields(Settings) if f.name in raw}
                return Preferences(settings=Settings(**values)), "Imported V3 settings. Save to keep them in V4."
            if type(raw.get("version")) is not int or raw["version"] != 1:
                raise ValueError("Unsupported V4 settings version")
            return Preferences(Settings(**raw["settings"]), CpuResources(**raw["resources"]),
                               raw["runtime"]), "Loaded V4 settings"
        except FileNotFoundError:
            return Preferences(), "Ready"
        except (OSError, TypeError, KeyError, ValueError) as exc:
            return Preferences(), f"Using defaults. Could not load {source.name}: {exc}"

    def save(self, prefs: Preferences) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp = NamedTemporaryFile(dir=self.path.parent, mode="w", encoding="utf-8", delete=False)
        try:
            with temp:
                json.dump({"version": 1, **asdict(prefs)}, temp, ensure_ascii=False, indent=2)
                temp.write("\n")
            os.replace(temp.name, self.path)
        finally:
            Path(temp.name).unlink(missing_ok=True)
