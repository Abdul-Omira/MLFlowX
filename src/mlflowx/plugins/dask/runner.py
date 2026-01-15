from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any

from ...core import Pipeline
from ...core.context import Context


@dataclass
class DaskExecutor:
    pipeline: Pipeline

    def run(self, inputs: Dict[str, Any], *, run=None) -> Dict[str, Any]:
        import importlib

        dask = importlib.import_module("dask")
        delayed = getattr(dask, "delayed")
        compute = getattr(dask, "compute") if hasattr(dask, "compute") else None

        state = dict(inputs)
        g = self.pipeline.dag.graph()
        # layer-by-layer execution
        frontier = [n for n in g.nodes() if g.in_degree(n) == 0]
        visited = set()
        while frontier:
            tasks = []
            for node_name in frontier:
                node = self.pipeline.dag.nodes[node_name]
                ctx = Context(run=run, step=node_name, config=node.config or {})
                tasks.append(delayed(self.pipeline._invoke)(node, state, ctx))  # type: ignore[arg-type]
            outs = [t.compute() for t in tasks] if compute is None else list(compute(*tasks))
            for out in outs:
                state.update(out)
            visited.update(frontier)
            next_frontier = []
            for n in list(g.nodes()):
                if n in visited:
                    continue
                if all(pred in visited for pred in g.predecessors(n)):
                    next_frontier.append(n)
            frontier = next_frontier
        return state
