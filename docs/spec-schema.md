# Pipeline Spec Schema

YAML keys:
- nodes: list of nodes
  - name: string (unique)
  - fn: string import path (e.g., `pkg.mod:callable`) or callable
  - description: optional string
  - config: optional object (passed to node via Context)
  - outputs: optional list of output keys to validate
- edges: list of [upstream, downstream]

Function signatures supported:
- `fn(inputs) -> dict`
- `fn(inputs, ctx) -> dict` (ctx includes run, step, artifact helpers)
