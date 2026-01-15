from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class ORTModel:
    path: str
    providers: List[str] | None = None

    def _load(self):
        import importlib

        ort = importlib.import_module("onnxruntime")
        sess_opts = getattr(ort, "SessionOptions")()
        return ort.InferenceSession(self.path, sess_options=sess_opts, providers=self.providers)

    def predict(self, inputs: Dict[str, Any]) -> List[Any]:
        sess = self._load()
        return sess.run(None, inputs)

