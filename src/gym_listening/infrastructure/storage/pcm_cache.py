"""Atomic per-turn cache for mono signed little-endian 16-bit PCM."""

import hashlib
import logging
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile


# Versioned format records the PCM layout, key and checksum of the entire payload.
MAGIC = b"GYM1:s16le:mono:24000\n"
LOG = logging.getLogger(__name__)


class PcmCache:
    def __init__(self, directory: Path):
        self.directory = directory

    def _path(self, key: str) -> Path:
        if not re.fullmatch("[0-9a-f]{64}", key):
            raise ValueError("Expected a SHA-256 cache key")
        return self.directory / (key + ".pcm")

    def get(self, key: str) -> bytes | None:
        try:
            data = self._path(key).read_bytes()
        except FileNotFoundError:
            return None
        prefix = MAGIC + bytes.fromhex(key)
        offset = len(prefix)
        pcm = data[offset + 32:]
        if (not data.startswith(prefix) or not pcm or len(pcm) % 2
                or hashlib.sha256(pcm).digest() != data[offset:offset + 32]):
            LOG.warning("Invalid PCM cache entry %s; regenerating", key)
            return None
        return pcm

    def put(self, key: str, pcm: bytes) -> None:
        path = self._path(key)
        if not pcm or len(pcm) % 2:
            raise ValueError("Expected complete mono PCM frames")
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False)
        try:
            with temp:
                temp.write(MAGIC + bytes.fromhex(key) + hashlib.sha256(pcm).digest())
                temp.write(pcm)
            os.replace(temp.name, path)
        finally:
            Path(temp.name).unlink(missing_ok=True)

    def clear(self) -> None:
        """Remove V4 cache entries. The caller must ensure generation is idle."""
        for path in self.directory.glob("*.pcm"):
            if re.fullmatch("[0-9a-f]{64}", path.stem):
                path.unlink(missing_ok=True)
