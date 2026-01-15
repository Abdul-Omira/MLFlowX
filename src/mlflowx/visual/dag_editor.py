from __future__ import annotations

"""Placeholder for a visual DAG editor.

Planned: schema definitions for nodes/edges, basic layout, and export/import.
"""

from dataclasses import dataclass
from typing import List


@dataclass
class VisualNode:
    id: str
    label: str


@dataclass
class VisualEdge:
    source: str
    target: str


def export_to_json(nodes: List[VisualNode], edges: List[VisualEdge]) -> dict:
    return {
        "nodes": [n.__dict__ for n in nodes],
        "edges": [e.__dict__ for e in edges],
    }

