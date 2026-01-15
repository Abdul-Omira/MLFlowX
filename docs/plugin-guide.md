# Plugin Development Guide

This guide explains how to build and register plugins for MLFlowX.

## Entrypoints

MLFlowX discovers plugins via Python entry points under the group `mlflowx.plugins`.

In `pyproject.toml` of your plugin package:

```toml
[project.entry-points."mlflowx.plugins"]
my-plugin = "my_package.module:factory"
```

The factory must be a callable accepting keyword args and returning your plugin instance.

## Factories

- Executors should expose `run(inputs: Dict[str, Any], *, run=None) -> Dict[str, Any]`.
- Model wrappers should provide `fit/predict` or `predict` methods as appropriate.

## Registration at runtime

You may also register a factory directly:

```python
from mlflowx.plugins.registry import registry
registry.register("name", factory)
```
