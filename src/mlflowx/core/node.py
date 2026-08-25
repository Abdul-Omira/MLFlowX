from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Node:
    name: str
    fn: Callable[[dict[str, Any]], dict[str, Any]]
    description: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    outputs: set[str] | None = None
    cache_keys: set[str] | None = None

    def run(self, inputs: dict[str, Any]) -> dict[str, Any]:
        return self.fn(inputs)
