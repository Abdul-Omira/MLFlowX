from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class HFPipeline:
    task: str
    model: str | None = None
    kwargs: Dict[str, Any] | None = None

    def _load(self):
        import importlib

        transformers = importlib.import_module("transformers")
        pipe = getattr(transformers, "pipeline")
        return pipe(self.task, model=self.model, **(self.kwargs or {}))

    def predict(self, inputs):
        p = self._load()
        return p(inputs)

