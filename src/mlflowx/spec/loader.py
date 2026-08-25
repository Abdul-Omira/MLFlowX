from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, ValidationError

from ..core import DAG, Node, Pipeline


def _load_callable(path: str):
    if ":" in path:
        mod, name = path.split(":", 1)
    else:
        mod, name = path.rsplit(".", 1)
    m = importlib.import_module(mod)
    return getattr(m, name)


class NodeSpec(BaseModel):
    name: str
    fn: Any
    description: str | None = ""
    config: dict[str, Any] = Field(default_factory=dict)
    outputs: list[str] | None = None
    cache_keys: list[str] | None = None


class PipelineSpec(BaseModel):
    nodes: list[NodeSpec]
    edges: list[list[str]] = Field(default_factory=list)


def load_pipeline(path: str | Path) -> Pipeline:
    raw = yaml.safe_load(Path(path).read_text())
    try:
        spec = PipelineSpec(**(raw or {}))
    except ValidationError as e:
        raise ValueError(f"Invalid pipeline spec: {e}")
    dag = DAG()
    name_to_node: dict[str, Node] = {}
    for nd in spec.nodes:
        fn = _load_callable(nd.fn) if isinstance(nd.fn, str) else nd.fn
        node = Node(
            nd.name,
            fn,
            description=nd.description or "",
            config=nd.config or {},
            outputs=set(nd.outputs) if nd.outputs else None,
            cache_keys=set(nd.cache_keys) if nd.cache_keys else None,
        )
        dag.add_node(node)
        name_to_node[node.name] = node
    for pair in spec.edges:
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError("Edge must be [upstream, downstream]")
        u, v = pair
        dag.add_edge(u, v)
    return Pipeline(dag)
