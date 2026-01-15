from mlflowx.core import DAG, Node, Pipeline
from mlflowx.core.cache import DiskCache


def test_disk_cache_prevents_recompute(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_WORKDIR", str(tmp_path / ".mlflowx"))
    calls = {"a": 0}

    def a(_):
        calls["a"] += 1
        return {"x": 1}

    dag = DAG()
    dag.add_node(Node("a", a, outputs={"x"}))
    pipe = Pipeline(dag, cache=DiskCache())
    out1 = pipe.run({})
    out2 = pipe.run({})
    assert out1 == out2 == {"x": 1}
    assert calls["a"] == 1


def test_retries_succeed_on_second_attempt():
    calls = {"b": 0}

    def b(_):
        calls["b"] += 1
        if calls["b"] < 2:
            raise RuntimeError("fail")
        return {"y": 2}

    dag = DAG()
    dag.add_node(Node("b", b, outputs={"y"}))
    pipe = Pipeline(dag, retries=2)
    out = pipe.run({})
    assert out["y"] == 2 and calls["b"] == 2

