from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from importlib import metadata
from typing import Any


@dataclass
class PluginRegistry:
    entrypoints: dict[str, Callable[..., Any]] = field(default_factory=dict)

    def register(self, name: str, factory: Callable[..., Any]) -> None:
        if name in self.entrypoints:
            raise ValueError(f"Plugin already registered: {name}")
        self.entrypoints[name] = factory

    def create(self, name: str, **kwargs: Any) -> Any:
        if name not in self.entrypoints:
            raise KeyError(f"Unknown plugin: {name}")
        return self.entrypoints[name](**kwargs)

    def load_entrypoints(self, group: str = "mlflowx.plugins") -> int:
        """Discover and register plugins from entry points.

        Returns the number of plugins loaded.
        """
        count = 0
        selected: Iterable[metadata.EntryPoint] = []
        try:
            eps = metadata.entry_points()
            if hasattr(eps, "select"):
                selected = list(eps.select(group=group))
            else:  # pragma: no cover - Python < 3.10 fallback
                selected = list(eps.get(group, metadata.EntryPoints()))
        except Exception:
            selected = []
        for ep in selected:
            try:
                self.register(ep.name, ep.load())
                count += 1
            except Exception:
                continue
        return count


registry = PluginRegistry()
