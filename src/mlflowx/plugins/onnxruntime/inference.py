from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ORTModel:
    path: str
    providers: list[str] | None = None

    def _load(self):
        import importlib

        ort = importlib.import_module("onnxruntime")
        sess_opts = ort.SessionOptions()
        return ort.InferenceSession(self.path, sess_options=sess_opts, providers=self.providers)

    def predict(self, inputs: dict[str, Any]) -> list[Any]:
        sess = self._load()
        return sess.run(None, inputs)

