from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .dag import Pipeline


@dataclass
class LocalExecutor:
    pipeline: Pipeline

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return self.pipeline.run(inputs)

