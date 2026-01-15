from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TFModel:
    model_fn: str

    def build(self):
        # model_fn should be importable callable returning a compiled model
        import importlib

        module_name, fn_name = self.model_fn.rsplit(".", 1)
        module = importlib.import_module(module_name)
        return getattr(module, fn_name)()

