from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TorchModule:
    module_cls: str
    kwargs: dict

    def _load_cls(self):
        import importlib

        module_name, cls_name = self.module_cls.rsplit(".", 1)
        module = importlib.import_module(module_name)
        return getattr(module, cls_name)

    def build(self):
        cls = self._load_cls()
        return cls(**self.kwargs)

