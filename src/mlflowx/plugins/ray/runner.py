from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ...core import Pipeline
from ...core.context import Context


@dataclass
class RayExecutor:
    pipeline: Pipeline

    def run(self, inputs: dict[str, Any], *, run=None) -> dict[str, Any]:
        import importlib

        ray = importlib.import_module("ray")

        @ray.remote
        def _invoke(node_name: str, state: dict[str, Any]) -> dict[str, Any]:
            # Minimal: invoke node sequentially through pipeline context
            node = self.pipeline.dag.nodes[node_name]
            ctx = Context(run=run, step=node_name, config=node.config or {})
            return self.pipeline._invoke(node, state, ctx)  # type: ignore[arg-type]

        state = dict(inputs)
        # Execute per topological layer in parallel (BFS by in-degree)
        g = self.pipeline.dag.graph()
        frontier = [n for n in g.nodes() if g.in_degree(n) == 0]
        visited = set()
        layer_idx = 0
        layers: list[list[str]] = []
        while frontier:
            layers.append(list(frontier))
            next_frontier = []
            for n in frontier:
                visited.add(n)
            for n in list(g.nodes()):
                if n in visited:
                    continue
                if all(pred in visited for pred in g.predecessors(n)):
                    next_frontier.append(n)
            frontier = next_frontier
            layer_idx += 1

        for layer in layers:
            refs = [_invoke.remote(n, state) for n in layer]
            outs = ray.get(refs)
            for out in outs:
                state.update(out)
        return state
