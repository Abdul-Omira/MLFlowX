from mlflowx.core import DAG, Node, Pipeline
from mlflowx.tracking import Experiment


def test_pipeline_logs_step_events(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
    exp = Experiment("ctx-exp")
    with exp.run() as r:
        def a(inputs, ctx):
            ctx.log("start a")
            return {"x": 1}

        def b(inputs, ctx):
            ctx.log(f"seen x={inputs['x']}")
            return {"y": inputs["x"] + 2}

        dag = DAG()
        dag.add_node(Node("a", a))
        dag.add_node(Node("b", b))
        dag.add_edge("a", "b")
        p = Pipeline(dag)
        out = p.run({}, run=r)
        assert out["y"] == 3

    # Verify events persisted
    import json
    data = json.loads((tmp_path / "tracking" / "ctx-exp" / r.run_id / "run.json").read_text())
    assert any(e.get("message") == "start a" for e in data.get("events", []))
    assert any("seen x=1" in e.get("message", "") for e in data.get("events", []))

