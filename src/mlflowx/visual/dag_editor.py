from __future__ import annotations

"""Placeholder for a visual DAG editor.

Planned: schema definitions for nodes/edges, basic layout, and export/import.
"""

from dataclasses import dataclass


@dataclass
class VisualNode:
    id: str
    label: str


@dataclass
class VisualEdge:
    source: str
    target: str


def export_to_json(nodes: list[VisualNode], edges: list[VisualEdge]) -> dict:
    return {
        "nodes": [n.__dict__ for n in nodes],
        "edges": [e.__dict__ for e in edges],
    }

