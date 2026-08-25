import importlib
import types

from mlflowx.core import DAG, Node, Pipeline
from mlflowx.plugins.dask import DaskExecutor
from mlflowx.plugins.ray import RayExecutor


def test_ray_executor_with_mock(monkeypatch):
    # Fake ray with simple passthrough remote/get
    class RemoteFn:
        def __init__(self, fn):
            self.fn = fn

        def remote(self, *a, **k):
            return self.fn(*a, **k)

    fake_ray = types.SimpleNamespace(remote=lambda f: RemoteFn(f), get=lambda x: x)

    def fake_import(name):
        if name == "ray":
            return fake_ray
        return importlib.import_module(name)

    monkeypatch.setattr("importlib.import_module", fake_import)

    dag = DAG()
    dag.add_node(Node("a", lambda _: {"x": 2}))
    p = Pipeline(dag)
    ex = RayExecutor(p)
    out = ex.run({})
    assert out["x"] == 2


def test_dask_executor_with_mock(monkeypatch):
    class FakeDelayed:
        def __init__(self, fn):
            self.fn = fn

        def __call__(self, *a, **k):
            return FakeTask(lambda: self.fn(*a, **k))

    class FakeTask:
        def __init__(self, thunk):
            self.thunk = thunk

        def compute(self):
            return self.thunk()

    fake_dask = types.SimpleNamespace(delayed=FakeDelayed)

    def fake_import(name):
        if name == "dask":
            return fake_dask
        return importlib.import_module(name)

    monkeypatch.setattr("importlib.import_module", fake_import)

    dag = DAG()
    dag.add_node(Node("a", lambda _: {"x": 3}))
    p = Pipeline(dag)
    ex = DaskExecutor(p)
    out = ex.run({})
    assert out["x"] == 3

