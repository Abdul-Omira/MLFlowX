from pathlib import Path
from mlflowx.core import DAG, Node, Pipeline
from mlflowx.tracking import Experiment


def test_save_artifact_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
    monkeypatch.setenv("MLFLOWX_ARTIFACTS_DIR", str(tmp_path / "artifacts"))
    exp = Experiment("art-exp")

    with exp.run() as r:
        def a(inputs, ctx):
            p = ctx.save_artifact("hello.txt", "hello world")
            assert p.exists() and p.name == "hello.txt"
            return {}

        def b(inputs, ctx):
            data = ctx.open_artifact("hello.txt")
            assert data == b"hello world"
            return {}

        dag = DAG()
        dag.add_node(Node("a", a))
        dag.add_node(Node("b", b))
        dag.add_edge("a", "b")
        Pipeline(dag).run({}, run=r)

    # verify artifact structure
    # artifacts/<run>/<step>/hello.txt exists
    run_dir = next((tmp_path / "artifacts").iterdir())
    assert (run_dir / "a" / "hello.txt").exists()

