from __future__ import annotations

import logging
import os
from pathlib import Path

from pydantic import BaseModel


class Settings(BaseModel):
    workdir: Path
    tracking_dir: Path
    artifacts_dir: Path
    log_level: str = "INFO"

    def ensure_dirs(self) -> None:
        self.workdir.mkdir(parents=True, exist_ok=True)
        self.tracking_dir.mkdir(parents=True, exist_ok=True)
        self.artifacts_dir.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    """Build settings from environment on each call."""
    s = Settings(
        workdir=Path(os.getenv("MLFLOWX_WORKDIR", ".mlflowx")).resolve(),
        tracking_dir=Path(os.getenv("MLFLOWX_TRACKING_DIR", ".mlflowx/tracking")).resolve(),
        artifacts_dir=Path(os.getenv("MLFLOWX_ARTIFACTS_DIR", ".mlflowx/artifacts")).resolve(),
        log_level=os.getenv("MLFLOWX_LOG_LEVEL", "INFO"),
    )
    s.ensure_dirs()
    # Configure root logger once
    level = getattr(logging, str(s.log_level).upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    return s
