"""MLFlowX - Universal, Modular, and Hyper-Extensible ML Pipeline Toolkit.

This package provides:
- Core DAG and node primitives
- Plugin registry and integration shims
- Experiment tracking and lineage basics
- CLI entrypoints and a FastAPI-based dashboard (skeleton)
"""

from .config import Settings

__all__ = ["Settings"]

