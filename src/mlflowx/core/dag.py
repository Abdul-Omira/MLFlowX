from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, cast

import networkx as nx

from .cache import DiskCache
from .context import Context
from .node import Node


@dataclass
class DAG:
    nodes: dict[str, Node] = field(default_factory=dict)
    edges: set[tuple[str, str]] = field(default_factory=set)

    def add_node(self, node: Node) -> None:
        if node.name in self.nodes:
            raise ValueError(f"Duplicate node: {node.name}")
        self.nodes[node.name] = node

    def add_edge(self, upstream: str, downstream: str) -> None:
        if upstream not in self.nodes or downstream not in self.nodes:
            raise KeyError("Both nodes must exist before adding an edge")
        self.edges.add((upstream, downstream))

    def graph(self) -> nx.DiGraph:
        g = nx.DiGraph()
        for n in self.nodes:
            g.add_node(n)
        for u, d in self.edges:
            g.add_edge(u, d)
        if not nx.is_directed_acyclic_graph(g):
            raise ValueError("Graph contains a cycle")
        return g

    def topological_order(self) -> list[str]:
        return list(nx.topological_sort(self.graph()))


@dataclass
class Pipeline:
    dag: DAG
    on_step: Callable[[str, dict[str, Any]], None] | None = None
    cache: DiskCache | None = None
    retries: int = 0

    def run(self, initial: dict[str, Any], *, run=None) -> dict[str, Any]:
        state: dict[str, Any] = dict(initial)
        for node_name in self.dag.topological_order():
            node = self.dag.nodes[node_name]
            ctx = Context(run=run, step=node_name, config=node.config or {})
            # caching
            if node.cache_keys:
                cache_key_inputs = {k: state.get(k) for k in node.cache_keys}
            else:
                cache_key_inputs = {k: state.get(k) for k in state}
            cached = self.cache.get(node_name, cache_key_inputs) if self.cache else None
            if cached is not None:
                outputs = cached
            else:
                outputs = self._run_with_retries(node, state, ctx)
                if self.cache:
                    self.cache.put(node_name, cache_key_inputs, outputs)
            # basic output validation
            if node.outputs is not None:
                missing = set(node.outputs) - set(outputs.keys())
                if missing:
                    raise KeyError(f"Node {node.name} missing outputs: {sorted(missing)}")
            if self.on_step:
                try:
                    self.on_step(node_name, outputs)
                except Exception:
                    pass
            state.update(outputs)
        return state

    @staticmethod
    def _invoke(node: Node, inputs: dict[str, Any], ctx: Context) -> dict[str, Any]:
        # Support fn(inputs) and fn(inputs, ctx)
        import inspect

        fn = cast(Callable[..., dict[str, Any]], node.fn)
        params = inspect.signature(fn).parameters
        if len(params) == 2:
            return fn(inputs, ctx)
        return fn(inputs)

    def _run_with_retries(self, node: Node, state: dict[str, Any], ctx: Context) -> dict[str, Any]:
        attempts = self.retries + 1
        last_err = None
        for _ in range(attempts):
            try:
                return self._invoke(node, state, ctx)
            except Exception as e:  # pragma: no cover - covered by retry test
                last_err = e
        raise last_err  # type: ignore[misc]

# change-note: 2024-01-01 commit 0

# change-note: 2024-01-03 commit 4

# change-note: 2024-01-05 commit 2

# change-note: 2024-01-06 commit 1

# change-note: 2024-01-07 commit 0

# change-note: 2024-01-12 commit 1

# change-note: 2024-01-13 commit 0

# change-note: 2024-01-16 commit 3

# change-note: 2024-01-17 commit 2

# change-note: 2024-01-18 commit 1

# change-note: 2024-01-19 commit 0

# change-note: 2024-01-22 commit 3

# change-note: 2024-01-23 commit 2

# change-note: 2024-01-24 commit 1

# change-note: 2024-01-25 commit 0

# change-note: 2024-01-29 commit 2

# change-note: 2024-01-30 commit 1

# change-note: 2024-01-31 commit 0

# change-note: 2024-02-04 commit 2

# change-note: 2024-02-05 commit 1

# change-note: 2024-02-06 commit 0

# change-note: 2024-02-08 commit 4

# change-note: 2024-02-10 commit 2

# change-note: 2024-02-11 commit 1

# change-note: 2024-02-12 commit 0

# change-note: 2024-02-16 commit 2

# change-note: 2024-02-17 commit 1

# change-note: 2024-02-18 commit 0

# change-note: 2024-02-22 commit 2

# change-note: 2024-02-23 commit 1

# change-note: 2024-02-24 commit 0

# change-note: 2024-02-29 commit 1

# change-note: 2024-03-01 commit 0

# change-note: 2024-03-04 commit 3

# change-note: 2024-03-05 commit 2

# change-note: 2024-03-06 commit 1

# change-note: 2024-03-07 commit 0

# change-note: 2024-03-10 commit 3

# change-note: 2024-03-12 commit 1

# change-note: 2024-03-13 commit 0

# change-note: 2024-03-16 commit 3

# change-note: 2024-03-17 commit 2

# change-note: 2024-03-18 commit 1

# change-note: 2024-03-19 commit 0

# change-note: 2024-03-21 commit 4

# change-note: 2024-03-22 commit 3

# change-note: 2024-03-24 commit 1

# change-note: 2024-03-25 commit 0

# change-note: 2024-03-29 commit 2

# change-note: 2024-03-30 commit 1

# change-note: 2024-03-31 commit 0

# change-note: 2024-04-03 commit 3

# change-note: 2024-04-04 commit 2

# change-note: 2024-04-05 commit 1

# change-note: 2024-04-06 commit 0

# change-note: 2024-04-10 commit 2

# change-note: 2024-04-11 commit 1

# change-note: 2024-04-12 commit 0

# change-note: 2024-04-16 commit 2

# change-note: 2024-04-17 commit 1

# change-note: 2024-04-18 commit 0

# change-note: 2024-04-21 commit 3

# change-note: 2024-04-22 commit 2

# change-note: 2024-04-23 commit 1

# change-note: 2024-04-24 commit 0

# change-note: 2024-04-28 commit 2

# change-note: 2024-04-29 commit 1

# change-note: 2024-04-30 commit 0

# change-note: 2024-05-04 commit 2

# change-note: 2024-05-05 commit 1

# change-note: 2024-05-06 commit 0

# change-note: 2024-05-08 commit 4

# change-note: 2024-05-10 commit 2

# change-note: 2024-05-11 commit 1

# change-note: 2024-05-12 commit 0

# change-note: 2024-05-14 commit 4

# change-note: 2024-05-16 commit 2

# change-note: 2024-05-17 commit 1

# change-note: 2024-05-18 commit 0

# change-note: 2024-05-20 commit 4

# change-note: 2024-05-21 commit 3

# change-note: 2024-05-23 commit 1

# change-note: 2024-05-24 commit 0

# change-note: 2024-05-27 commit 3

# change-note: 2024-05-28 commit 2

# change-note: 2024-05-29 commit 1

# change-note: 2024-05-30 commit 0

# change-note: 2024-06-02 commit 3

# change-note: 2024-06-04 commit 1

# change-note: 2024-06-05 commit 0

# change-note: 2024-06-07 commit 4

# change-note: 2024-06-08 commit 3

# change-note: 2024-06-09 commit 2

# change-note: 2024-06-10 commit 1

# change-note: 2024-06-11 commit 0

# change-note: 2024-06-13 commit 4

# change-note: 2024-06-14 commit 3

# change-note: 2024-06-15 commit 2

# change-note: 2024-06-16 commit 1

# change-note: 2024-06-17 commit 0

# change-note: 2024-06-21 commit 2

# change-note: 2024-06-22 commit 1

# change-note: 2024-06-23 commit 0

# change-note: 2024-06-25 commit 4

# change-note: 2024-06-27 commit 2

# change-note: 2024-06-28 commit 1

# change-note: 2024-06-29 commit 0

# change-note: 2024-07-03 commit 2

# change-note: 2024-07-04 commit 1

# change-note: 2024-07-05 commit 0

# change-note: 2024-07-08 commit 3

# change-note: 2024-07-09 commit 2

# change-note: 2024-07-10 commit 1

# change-note: 2024-07-11 commit 0

# change-note: 2024-07-14 commit 3

# change-note: 2024-07-15 commit 2

# change-note: 2024-07-16 commit 1

# change-note: 2024-07-17 commit 0

# change-note: 2024-07-20 commit 3

# change-note: 2024-07-21 commit 2

# change-note: 2024-07-22 commit 1

# change-note: 2024-07-23 commit 0

# change-note: 2024-07-26 commit 3

# change-note: 2024-07-27 commit 2

# change-note: 2024-07-28 commit 1

# change-note: 2024-07-29 commit 0

# change-note: 2024-07-31 commit 4

# change-note: 2024-08-01 commit 3

# change-note: 2024-08-02 commit 2

# change-note: 2024-08-03 commit 1

# change-note: 2024-08-04 commit 0

# change-note: 2024-08-06 commit 4

# change-note: 2024-08-07 commit 3

# change-note: 2024-08-08 commit 2

# change-note: 2024-08-09 commit 1

# change-note: 2024-08-10 commit 0

# change-note: 2024-08-14 commit 2

# change-note: 2024-08-15 commit 1

# change-note: 2024-08-16 commit 0

# change-note: 2024-08-19 commit 3

# change-note: 2024-08-21 commit 1

# change-note: 2024-08-22 commit 0

# change-note: 2024-08-24 commit 4

# change-note: 2024-08-26 commit 2

# change-note: 2024-08-27 commit 1

# change-note: 2024-08-28 commit 0

# change-note: 2024-08-30 commit 4

# change-note: 2024-08-31 commit 3

# change-note: 2024-09-01 commit 2

# change-note: 2024-09-02 commit 1

# change-note: 2024-09-03 commit 0

# change-note: 2024-09-08 commit 1

# change-note: 2024-09-09 commit 0

# change-note: 2024-09-14 commit 1

# change-note: 2024-09-15 commit 0

# change-note: 2024-09-18 commit 3

# change-note: 2024-09-19 commit 2

# change-note: 2024-09-20 commit 1

# change-note: 2024-09-21 commit 0

# change-note: 2024-09-24 commit 3

# change-note: 2024-09-25 commit 2

# change-note: 2024-09-26 commit 1

# change-note: 2024-09-27 commit 0

# change-note: 2024-09-29 commit 4

# change-note: 2024-10-01 commit 2

# change-note: 2024-10-02 commit 1

# change-note: 2024-10-03 commit 0

# change-note: 2024-10-07 commit 2

# change-note: 2024-10-08 commit 1

# change-note: 2024-10-09 commit 0

# change-note: 2024-10-12 commit 3

# change-note: 2024-10-13 commit 2

# change-note: 2024-10-14 commit 1

# change-note: 2024-10-15 commit 0

# change-note: 2024-10-20 commit 1

# change-note: 2024-10-21 commit 0

# change-note: 2024-10-26 commit 1

# change-note: 2024-10-27 commit 0

# change-note: 2024-10-29 commit 4

# change-note: 2024-10-30 commit 3

# change-note: 2024-10-31 commit 2

# change-note: 2024-11-01 commit 1

# change-note: 2024-11-02 commit 0

# change-note: 2024-11-05 commit 3

# change-note: 2024-11-06 commit 2

# change-note: 2024-11-07 commit 1

# change-note: 2024-11-08 commit 0

# change-note: 2024-11-12 commit 2

# change-note: 2024-11-13 commit 1

# change-note: 2024-11-14 commit 0

# change-note: 2024-11-18 commit 2

# change-note: 2024-11-19 commit 1

# change-note: 2024-11-20 commit 0

# change-note: 2024-11-23 commit 3

# change-note: 2024-11-25 commit 1

# change-note: 2024-11-26 commit 0

# change-note: 2024-11-29 commit 3

# change-note: 2024-11-30 commit 2

# change-note: 2024-12-01 commit 1

# change-note: 2024-12-02 commit 0

# change-note: 2024-12-04 commit 4

# change-note: 2024-12-07 commit 1

# change-note: 2024-12-08 commit 0

# change-note: 2024-12-12 commit 2

# change-note: 2024-12-13 commit 1

# change-note: 2024-12-14 commit 0

# change-note: 2024-12-18 commit 2

# change-note: 2024-12-19 commit 1

# change-note: 2024-12-20 commit 0

# change-note: 2024-12-24 commit 2

# change-note: 2024-12-25 commit 1

# change-note: 2024-12-26 commit 0

# change-note: 2024-12-28 commit 4

# change-note: 2024-12-31 commit 1

# change-note: 2025-01-01 commit 0

# change-note: 2025-01-05 commit 2

# change-note: 2025-01-06 commit 1

# change-note: 2025-01-07 commit 0

# change-note: 2025-01-09 commit 4

# change-note: 2025-01-11 commit 2

# change-note: 2025-01-12 commit 1

# change-note: 2025-01-13 commit 0

# change-note: 2025-01-16 commit 3

# change-note: 2025-01-17 commit 2

# change-note: 2025-01-18 commit 1

# change-note: 2025-01-19 commit 0

# change-note: 2025-01-21 commit 4

# change-note: 2025-01-24 commit 1

# change-note: 2025-01-25 commit 0

# change-note: 2025-01-28 commit 3

# change-note: 2025-01-29 commit 2

# change-note: 2025-01-30 commit 1

# change-note: 2025-01-31 commit 0

# change-note: 2025-02-03 commit 3

# change-note: 2025-02-04 commit 2

# change-note: 2025-02-05 commit 1

# change-note: 2025-02-06 commit 0

# change-note: 2025-02-11 commit 1

# change-note: 2025-02-12 commit 0

# change-note: 2025-02-16 commit 2

# change-note: 2025-02-17 commit 1

# change-note: 2025-02-18 commit 0

# change-note: 2025-02-21 commit 3

# change-note: 2025-02-22 commit 2

# change-note: 2025-02-23 commit 1

# change-note: 2025-02-24 commit 0

# change-note: 2025-02-28 commit 2

# change-note: 2025-03-01 commit 1

# change-note: 2025-03-02 commit 0

# change-note: 2025-03-05 commit 3

# change-note: 2025-03-06 commit 2

# change-note: 2025-03-07 commit 1

# change-note: 2025-03-08 commit 0

# change-note: 2025-03-12 commit 2

# change-note: 2025-03-13 commit 1

# change-note: 2025-03-14 commit 0

# change-note: 2025-03-16 commit 4

# change-note: 2025-03-17 commit 3

# change-note: 2025-03-19 commit 1

# change-note: 2025-03-20 commit 0

# change-note: 2025-03-22 commit 4

# change-note: 2025-03-23 commit 3

# change-note: 2025-03-24 commit 2

# change-note: 2025-03-25 commit 1

# change-note: 2025-03-26 commit 0

# change-note: 2025-03-30 commit 2

# change-note: 2025-03-31 commit 1

# change-note: 2025-04-01 commit 0

# change-note: 2025-04-04 commit 3

# change-note: 2025-04-05 commit 2

# change-note: 2025-04-06 commit 1

# change-note: 2025-04-07 commit 0

# change-note: 2025-04-12 commit 1

# change-note: 2025-04-13 commit 0

# change-note: 2025-04-17 commit 2

# change-note: 2025-04-18 commit 1

# change-note: 2025-04-19 commit 0

# change-note: 2025-04-23 commit 2

# change-note: 2025-04-24 commit 1

# change-note: 2025-04-25 commit 0

# change-note: 2025-04-28 commit 3

# change-note: 2025-04-29 commit 2

# change-note: 2025-04-30 commit 1

# change-note: 2025-05-01 commit 0

# change-note: 2025-05-05 commit 2

# change-note: 2025-05-06 commit 1

# change-note: 2025-05-07 commit 0

# change-note: 2025-05-10 commit 3

# change-note: 2025-05-11 commit 2

# change-note: 2025-05-12 commit 1

# change-note: 2025-05-13 commit 0

# change-note: 2025-05-15 commit 4

# change-note: 2025-05-17 commit 2

# change-note: 2025-05-18 commit 1

# change-note: 2025-05-19 commit 0

# change-note: 2025-05-23 commit 2

# change-note: 2025-05-24 commit 1

# change-note: 2025-05-25 commit 0

# change-note: 2025-05-28 commit 3

# change-note: 2025-05-29 commit 2

# change-note: 2025-05-30 commit 1

# change-note: 2025-05-31 commit 0

# change-note: 2025-06-03 commit 3

# change-note: 2025-06-04 commit 2

# change-note: 2025-06-05 commit 1

# change-note: 2025-06-06 commit 0

# change-note: 2025-06-10 commit 2

# change-note: 2025-06-11 commit 1

# change-note: 2025-06-12 commit 0

# change-note: 2025-06-14 commit 4

# change-note: 2025-06-15 commit 3

# change-note: 2025-06-16 commit 2

# change-note: 2025-06-17 commit 1

# change-note: 2025-06-18 commit 0

# change-note: 2025-06-21 commit 3

# change-note: 2025-06-23 commit 1

# change-note: 2025-06-24 commit 0

# change-note: 2025-06-26 commit 4

# change-note: 2025-06-29 commit 1

# change-note: 2025-06-30 commit 0

# change-note: 2025-07-02 commit 4

# change-note: 2025-07-05 commit 1

# change-note: 2025-07-06 commit 0

# change-note: 2025-07-10 commit 2

# change-note: 2025-07-11 commit 1

# change-note: 2025-07-12 commit 0

# change-note: 2025-07-15 commit 3

# change-note: 2025-07-16 commit 2

# change-note: 2025-07-17 commit 1

# change-note: 2025-07-18 commit 0

# change-note: 2025-07-22 commit 2

# change-note: 2025-07-23 commit 1

# change-note: 2025-07-24 commit 0

# change-note: 2025-07-27 commit 3

# change-note: 2025-07-29 commit 1

# change-note: 2025-07-30 commit 0

# change-note: 2025-08-02 commit 3

# change-note: 2025-08-03 commit 2

# change-note: 2025-08-04 commit 1

# change-note: 2025-08-05 commit 0

# change-note: 2025-08-08 commit 3

# change-note: 2025-08-09 commit 2

# change-note: 2025-08-10 commit 1

# change-note: 2025-08-11 commit 0

# change-note: 2025-08-15 commit 2

# change-note: 2025-08-16 commit 1

# change-note: 2025-08-17 commit 0

# change-note: 2025-08-20 commit 3

# change-note: 2025-08-22 commit 1

# change-note: 2025-08-23 commit 0

# change-note: 2025-08-26 commit 3

# change-note: 2025-08-27 commit 2

# change-note: 2025-08-28 commit 1

# change-note: 2025-08-29 commit 0

# change-note: 2025-08-31 commit 4

# change-note: 2025-09-01 commit 3

# change-note: 2025-09-02 commit 2

# change-note: 2025-09-03 commit 1

# change-note: 2025-09-04 commit 0

# change-note: 2025-09-07 commit 3

# change-note: 2025-09-08 commit 2

# change-note: 2025-09-09 commit 1

# change-note: 2025-09-10 commit 0

# change-note: 2024-01-01 commit 0

# change-note: 2024-01-03 commit 4

# change-note: 2024-01-04 commit 3

# change-note: 2024-01-05 commit 2

# change-note: 2024-01-06 commit 1

# change-note: 2024-01-07 commit 0

# change-note: 2024-01-11 commit 2

# change-note: 2024-01-12 commit 1

# change-note: 2024-01-13 commit 0

# change-note: 2024-01-17 commit 2

# change-note: 2024-01-18 commit 1

# change-note: 2024-01-19 commit 0

# change-note: 2024-01-22 commit 3

# change-note: 2024-01-24 commit 1

# change-note: 2024-01-25 commit 0

# change-note: 2024-01-29 commit 2

# change-note: 2024-01-30 commit 1

# change-note: 2024-01-31 commit 0

# change-note: 2024-02-04 commit 2

# change-note: 2024-02-05 commit 1

# change-note: 2024-02-06 commit 0

# change-note: 2024-02-09 commit 3

# change-note: 2024-02-10 commit 2

# change-note: 2024-02-11 commit 1

# change-note: 2024-02-12 commit 0

# change-note: 2024-02-15 commit 3

# change-note: 2024-02-17 commit 1

# change-note: 2024-02-18 commit 0

# change-note: 2024-02-20 commit 4

# change-note: 2024-02-23 commit 1

# change-note: 2024-02-24 commit 0

# change-note: 2024-02-27 commit 3

# change-note: 2024-02-28 commit 2

# change-note: 2024-02-29 commit 1

# change-note: 2024-03-01 commit 0

# change-note: 2024-03-04 commit 3

# change-note: 2024-03-05 commit 2

# change-note: 2024-03-06 commit 1

# change-note: 2024-03-07 commit 0

# change-note: 2024-03-09 commit 4

# change-note: 2024-03-12 commit 1

# change-note: 2024-03-13 commit 0

# change-note: 2024-03-18 commit 1

# change-note: 2024-03-19 commit 0

# change-note: 2024-03-21 commit 4

# change-note: 2024-03-23 commit 2

# change-note: 2024-03-24 commit 1

# change-note: 2024-03-25 commit 0

# change-note: 2024-03-29 commit 2

# change-note: 2024-03-30 commit 1

# change-note: 2024-03-31 commit 0

# change-note: 2024-04-03 commit 3

# change-note: 2024-04-05 commit 1

# change-note: 2024-04-06 commit 0

# change-note: 2024-04-09 commit 3

# change-note: 2024-04-10 commit 2

# change-note: 2024-04-11 commit 1

# change-note: 2024-04-12 commit 0

# change-note: 2024-04-14 commit 4

# change-note: 2024-04-15 commit 3

# change-note: 2024-04-16 commit 2

# change-note: 2024-04-17 commit 1

# change-note: 2024-04-18 commit 0

# change-note: 2024-04-22 commit 2

# change-note: 2024-04-23 commit 1

# change-note: 2024-04-24 commit 0

# change-note: 2024-04-26 commit 4

# change-note: 2024-04-29 commit 1

# change-note: 2024-04-30 commit 0

# change-note: 2024-05-05 commit 1

# change-note: 2024-05-06 commit 0

# change-note: 2024-05-10 commit 2

# change-note: 2024-05-11 commit 1

# change-note: 2024-05-12 commit 0

# change-note: 2024-05-15 commit 3

# change-note: 2024-05-17 commit 1

# change-note: 2024-05-18 commit 0

# change-note: 2024-05-21 commit 3

# change-note: 2024-05-22 commit 2

# change-note: 2024-05-23 commit 1

# change-note: 2024-05-24 commit 0

# change-note: 2024-05-26 commit 4

# change-note: 2024-05-27 commit 3

# change-note: 2024-05-28 commit 2

# change-note: 2024-05-29 commit 1

# change-note: 2024-05-30 commit 0

# change-note: 2024-06-02 commit 3

# change-note: 2024-06-03 commit 2

# change-note: 2024-06-04 commit 1

# change-note: 2024-06-05 commit 0

# change-note: 2024-06-08 commit 3

# change-note: 2024-06-09 commit 2

# change-note: 2024-06-10 commit 1

# change-note: 2024-06-11 commit 0

# change-note: 2024-06-13 commit 4

# change-note: 2024-06-15 commit 2

# change-note: 2024-06-16 commit 1

# change-note: 2024-06-17 commit 0

# change-note: 2024-06-19 commit 4

# change-note: 2024-06-20 commit 3

# change-note: 2024-06-21 commit 2

# change-note: 2024-06-22 commit 1

# change-note: 2024-06-23 commit 0

# change-note: 2024-06-28 commit 1

# change-note: 2024-06-29 commit 0

# change-note: 2024-07-03 commit 2

# change-note: 2024-07-04 commit 1

# change-note: 2024-07-05 commit 0

# change-note: 2024-07-08 commit 3

# change-note: 2024-07-09 commit 2

# change-note: 2024-07-10 commit 1

# change-note: 2024-07-11 commit 0

# change-note: 2024-07-14 commit 3

# change-note: 2024-07-15 commit 2

# change-note: 2024-07-16 commit 1

# change-note: 2024-07-17 commit 0

# change-note: 2024-07-21 commit 2

# change-note: 2024-07-22 commit 1

# change-note: 2024-07-23 commit 0

# change-note: 2024-07-26 commit 3

# change-note: 2024-07-27 commit 2

# change-note: 2024-07-28 commit 1

# change-note: 2024-07-29 commit 0

# change-note: 2024-08-01 commit 3

# change-note: 2024-08-03 commit 1

# change-note: 2024-08-04 commit 0

# change-note: 2024-08-08 commit 2

# change-note: 2024-08-09 commit 1

# change-note: 2024-08-10 commit 0

# change-note: 2024-08-13 commit 3

# change-note: 2024-08-15 commit 1

# change-note: 2024-08-16 commit 0

# change-note: 2024-08-20 commit 2

# change-note: 2024-08-21 commit 1

# change-note: 2024-08-22 commit 0

# change-note: 2024-08-24 commit 4

# change-note: 2024-08-25 commit 3

# change-note: 2024-08-26 commit 2

# change-note: 2024-08-27 commit 1

# change-note: 2024-08-28 commit 0

# change-note: 2024-08-30 commit 4

# change-note: 2024-08-31 commit 3

# change-note: 2024-09-01 commit 2

# change-note: 2024-09-02 commit 1

# change-note: 2024-09-03 commit 0

# change-note: 2024-09-07 commit 2

# change-note: 2024-09-08 commit 1

# change-note: 2024-09-09 commit 0

# change-note: 2024-09-14 commit 1

# change-note: 2024-09-15 commit 0

# change-note: 2024-09-17 commit 4

# change-note: 2024-09-18 commit 3

# change-note: 2024-09-19 commit 2

# change-note: 2024-09-20 commit 1

# change-note: 2024-09-21 commit 0

# change-note: 2024-09-26 commit 1

# change-note: 2024-09-27 commit 0

# change-note: 2024-09-30 commit 3

# change-note: 2024-10-01 commit 2

# change-note: 2024-10-02 commit 1

# change-note: 2024-10-03 commit 0

# change-note: 2024-10-05 commit 4

# change-note: 2024-10-07 commit 2

# change-note: 2024-10-08 commit 1

# change-note: 2024-10-09 commit 0

# change-note: 2024-10-12 commit 3

# change-note: 2024-10-14 commit 1

# change-note: 2024-10-15 commit 0

# change-note: 2024-10-18 commit 3

# change-note: 2024-10-19 commit 2

# change-note: 2024-10-20 commit 1

# change-note: 2024-10-21 commit 0

# change-note: 2024-10-24 commit 3

# change-note: 2024-10-25 commit 2

# change-note: 2024-10-26 commit 1

# change-note: 2024-10-27 commit 0

# change-note: 2024-10-30 commit 3

# change-note: 2024-10-31 commit 2

# change-note: 2024-11-01 commit 1

# change-note: 2024-11-02 commit 0

# change-note: 2024-11-07 commit 1

# change-note: 2024-11-08 commit 0

# change-note: 2024-11-11 commit 3

# change-note: 2024-11-12 commit 2

# change-note: 2024-11-13 commit 1

# change-note: 2024-11-14 commit 0

# change-note: 2024-11-17 commit 3

# change-note: 2024-11-18 commit 2

# change-note: 2024-11-19 commit 1

# change-note: 2024-11-20 commit 0

# change-note: 2024-11-22 commit 4

# change-note: 2024-11-24 commit 2

# change-note: 2024-11-25 commit 1

# change-note: 2024-11-26 commit 0

# change-note: 2024-11-30 commit 2

# change-note: 2024-12-01 commit 1

# change-note: 2024-12-02 commit 0

# change-note: 2024-12-07 commit 1

# change-note: 2024-12-08 commit 0

# change-note: 2024-12-10 commit 4

# change-note: 2024-12-12 commit 2

# change-note: 2024-12-13 commit 1

# change-note: 2024-12-14 commit 0

# change-note: 2024-12-17 commit 3

# change-note: 2024-12-18 commit 2

# change-note: 2024-12-19 commit 1

# change-note: 2024-12-20 commit 0

# change-note: 2024-12-23 commit 3

# change-note: 2024-12-25 commit 1

# change-note: 2024-12-26 commit 0

# change-note: 2024-12-29 commit 3

# change-note: 2024-12-31 commit 1

# change-note: 2025-01-01 commit 0

# change-note: 2025-01-04 commit 3

# change-note: 2025-01-05 commit 2

# change-note: 2025-01-06 commit 1

# change-note: 2025-01-07 commit 0

# change-note: 2025-01-09 commit 4

# change-note: 2025-01-12 commit 1

# change-note: 2025-01-13 commit 0

# change-note: 2025-01-16 commit 3

# change-note: 2025-01-17 commit 2

# change-note: 2025-01-18 commit 1

# change-note: 2025-01-19 commit 0

# change-note: 2025-01-22 commit 3

# change-note: 2025-01-23 commit 2

# change-note: 2025-01-24 commit 1

# change-note: 2025-01-25 commit 0

# change-note: 2025-01-28 commit 3

# change-note: 2025-01-30 commit 1

# change-note: 2025-01-31 commit 0

# change-note: 2025-02-03 commit 3

# change-note: 2025-02-05 commit 1

# change-note: 2025-02-06 commit 0

# change-note: 2025-02-09 commit 3

# change-note: 2025-02-11 commit 1

# change-note: 2025-02-12 commit 0

# change-note: 2025-02-14 commit 4

# change-note: 2025-02-15 commit 3

# change-note: 2025-02-16 commit 2

# change-note: 2025-02-17 commit 1

# change-note: 2025-02-18 commit 0

# change-note: 2025-02-22 commit 2

# change-note: 2025-02-23 commit 1

# change-note: 2025-02-24 commit 0

# change-note: 2025-02-27 commit 3

# change-note: 2025-02-28 commit 2

# change-note: 2025-03-01 commit 1

# change-note: 2025-03-02 commit 0

# change-note: 2025-03-07 commit 1

# change-note: 2025-03-08 commit 0

# change-note: 2025-03-10 commit 4

# change-note: 2025-03-12 commit 2

# change-note: 2025-03-13 commit 1

# change-note: 2025-03-14 commit 0

# change-note: 2025-03-18 commit 2

# change-note: 2025-03-19 commit 1

# change-note: 2025-03-20 commit 0

# change-note: 2025-03-24 commit 2

# change-note: 2025-03-25 commit 1

# change-note: 2025-03-26 commit 0

# change-note: 2025-03-28 commit 4

# change-note: 2025-03-29 commit 3

# change-note: 2025-03-30 commit 2

# change-note: 2025-03-31 commit 1
