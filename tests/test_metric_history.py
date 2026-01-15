from mlflowx.core import DAG, Node, Pipeline
from mlflowx.tracking import Experiment


def test_metric_history_logged_with_context(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
    exp = Experiment("hist-exp")
    with exp.run() as r:
        def a(inputs, ctx):
            ctx.log_metric("loss", 1.0)
            return {"x": 1}

        def b(inputs, ctx):
            ctx.log_metric("loss", 0.5)
            return {"y": inputs["x"]}

        dag = DAG()
        dag.add_node(Node("a", a))
        dag.add_node(Node("b", b))
        dag.add_edge("a", "b")
        Pipeline(dag).run({}, run=r)

    import json, os
    run_dir = next((tmp_path / "tracking" / "hist-exp").iterdir())
    data = json.loads((run_dir / "run.json").read_text())
    series = data["metric_history"]["loss"]
    assert len(series) == 2
    assert {p["step"] for p in series} == {"a", "b"}

