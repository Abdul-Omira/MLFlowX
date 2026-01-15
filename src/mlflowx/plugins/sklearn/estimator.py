from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class SklearnEstimator:
    model_cls: str
    params: Dict[str, Any]

    def _load_cls(self):
        # Lazy import to avoid hard dependency
        import importlib

        module_name, cls_name = self.model_cls.rsplit(".", 1)
        module = importlib.import_module(module_name)
        return getattr(module, cls_name)

    def fit(self, X, y):
        cls = self._load_cls()
        self.model = cls(**self.params)
        return self.model.fit(X, y)

    def predict(self, X):
        return self.model.predict(X)

