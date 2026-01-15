from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional, Set, Iterable


@dataclass
class Node:
    name: str
    fn: Callable[[Dict[str, Any]], Dict[str, Any]]
    description: str = ""
    config: Dict[str, Any] = field(default_factory=dict)
    outputs: Optional[Set[str]] = None
    cache_keys: Optional[Set[str]] = None

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        return self.fn(inputs)
