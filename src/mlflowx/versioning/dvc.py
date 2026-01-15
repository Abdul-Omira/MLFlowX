from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class DVC:
    root: Path = Path(".")

    def _run(self, *args: str, env: Optional[dict] = None) -> subprocess.CompletedProcess:
        return subprocess.run([
            "dvc",
            *args,
        ], cwd=str(self.root), env={**os.environ, **(env or {})}, check=False, capture_output=True, text=True)

    def init(self) -> bool:
        res = self._run("init")
        return res.returncode == 0

    def add(self, path: Path) -> bool:
        res = self._run("add", str(path))
        return res.returncode == 0

    def push(self) -> bool:
        res = self._run("push")
        return res.returncode == 0

