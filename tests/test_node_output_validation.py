import pytest

from mlflowx.core import DAG, Node, Pipeline


def test_missing_declared_outputs_raises():
    def a(_):
        return {"x": 1}

    dag = DAG()
    dag.add_node(Node("a", a, outputs={"x", "y"}))

    with pytest.raises(KeyError):
        Pipeline(dag).run({})

