from pathlib import Path
from textwrap import dedent

from mlflowx.spec import load_pipeline


def test_load_pipeline_from_yaml(tmp_path):
    yml = dedent(
        """
        nodes:
          - name: a
            fn: x_tests.sample_funcs:adder
            outputs: [x]
          - name: b
            fn: x_tests.sample_funcs:mul
            outputs: [y]
        edges:
          - [a, b]
        """
    )
    p = tmp_path / "pipe.yaml"
    p.write_text(yml)

    # create a sample funcs module under tests namespace
    pkg = tmp_path / "x_tests"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "sample_funcs.py").write_text(
        """
def adder(_):
    return {"x": 2}

def mul(inputs):
    return {"y": inputs["x"] * 5}
"""
    )

    import sys
    sys.modules.pop("x_tests.sample_funcs", None)
    sys.modules.pop("x_tests", None)
    sys.path.insert(0, str(tmp_path))
    try:
        pipe = load_pipeline(p)
        out = pipe.run({})
        assert out["y"] == 10
    finally:
        sys.path.remove(str(tmp_path))
