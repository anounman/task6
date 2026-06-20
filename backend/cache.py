from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from typing import Any

from .config import Settings


def cache_key(**values: Any) -> str:
    payload = json.dumps(values, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class MediaCache:
    def __init__(self, settings: Settings):
        self.root = settings.cache_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def get(self, key: str, suffix: str = ".mp4") -> Path | None:
        path = self.root / f"{key}{suffix}"
        return path if path.is_file() else None

    def put(self, key: str, source: Path, suffix: str = ".mp4") -> Path:
        target = self.root / f"{key}{suffix}"
        temp = target.with_suffix(target.suffix + ".tmp")
        shutil.copy2(source, temp)
        temp.replace(target)
        return target

    def copy_to(self, cached: Path, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(cached, target)
        return target

