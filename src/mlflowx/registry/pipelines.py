from __future__ import annotations

import builtins
from dataclasses import dataclass
from pathlib import Path

from ..config import get_settings


@dataclass
class PipelineRegistry:
    base: Path | None = None

    @property
    def root(self) -> Path:
        return (self.base or get_settings().workdir) / "pipelines"

    def register(self, name: str, path: Path) -> Path:
        self.root.mkdir(parents=True, exist_ok=True)
        dest = self.root / f"{name}.yaml"
        dest.write_text(Path(path).read_text())
        return dest

    def list(self) -> builtins.list[str]:
        if not self.root.exists():
            return []
        return [p.stem for p in sorted(self.root.glob("*.yaml"))]

    def path_for(self, name: str) -> Path:
        p = self.root / f"{name}.yaml"
        if not p.exists():
            raise FileNotFoundError(name)
        return p

