from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Union, Dict, Any

from ..tracking import Run
from ..config import get_settings


@dataclass
class Context:
    """Execution context passed to nodes when available.

    Provides access to the current tracking run and artifacts directory,
    and lightweight logging utilities.
    """

    run: Optional[Run] = None
    step: Optional[str] = None
    artifacts_dir: Path = field(default_factory=lambda: get_settings().artifacts_dir)
    logs: List[str] = field(default_factory=list)
    config: Dict[str, Any] = field(default_factory=dict)

    def log(self, message: str) -> None:
        self.logs.append(message)
        if self.run is not None:
            self.run.log_event({"step": self.step, "message": message})

    # Artifact helpers
    def _step_artifact_dir(self) -> Path:
        base = self.artifacts_dir
        run_id = self.run.run_id if self.run else "no-run"
        step = self.step or "no-step"
        path = base / run_id / step
        path.mkdir(parents=True, exist_ok=True)
        return path

    def save_artifact(self, name: str, data: Union[str, bytes, Path]) -> Path:
        """Save an artifact under artifacts_dir/<run>/<step>/<name>.

        Accepts raw bytes/str or a source file path.
        """
        target = self._step_artifact_dir() / name
        if isinstance(data, Path):
            target.write_bytes(data.read_bytes())
        elif isinstance(data, bytes):
            target.write_bytes(data)
        else:
            target.write_text(str(data))
        if self.run is not None:
            self.run.log_event({"step": self.step, "artifact": str(target)})
        return target

    def open_artifact(self, name: str) -> bytes:
        # Search current step dir first, then any step under this run
        p = self._step_artifact_dir() / name
        if p.exists():
            return p.read_bytes()
        base = self.artifacts_dir / (self.run.run_id if self.run else "no-run")
        for step_dir in base.iterdir() if base.exists() else []:
            q = step_dir / name
            if q.exists():
                return q.read_bytes()
        raise FileNotFoundError(name)

    # Metrics helpers
    def log_metric(self, key: str, value: float) -> None:
        if self.run is None:
            return
        self.run._append_metric_history(key, float(value), step=self.step)
        self.run.metrics[key] = float(value)
        self.run._persist()
