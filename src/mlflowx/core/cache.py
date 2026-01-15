from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

from ..config import get_settings


def _stable_hash(obj: Any) -> str:
    b = json.dumps(obj, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(b).hexdigest()[:16]


@dataclass
class DiskCache:
    base: Path | None = None

    @property
    def root(self) -> Path:
        return (self.base or get_settings().workdir) / ".cache"

    def get(self, node: str, inputs: Dict[str, Any]) -> Dict[str, Any] | None:
        h = _stable_hash(inputs)
        f = self.root / node / f"{h}.json"
        if f.exists():
            return json.loads(f.read_text())
        return None

    def put(self, node: str, inputs: Dict[str, Any], outputs: Dict[str, Any]) -> None:
        h = _stable_hash(inputs)
        d = self.root / node
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{h}.json").write_text(json.dumps(outputs, default=str))

