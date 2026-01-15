from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any

from .dag import Pipeline


@dataclass
class LocalExecutor:
    pipeline: Pipeline

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        return self.pipeline.run(inputs)

