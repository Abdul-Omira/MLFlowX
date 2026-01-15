import importlib.util
import sys
import pytest


@pytest.mark.skipif(importlib.util.find_spec("sklearn") is None, reason="sklearn not available")
def test_tabular_basic_example_runs():
    import runpy
    from pathlib import Path
    here = Path(__file__).resolve()
    repo = here.parents[1]
    script = repo / "examples" / "tabular_basic.py"
    runpy.run_path(str(script), run_name="__main__")
