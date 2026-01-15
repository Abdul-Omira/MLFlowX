import time
import sys
from pathlib import Path
from textwrap import dedent

from fastapi.testclient import TestClient

from mlflowx.server import create_app


def test_pipeline_scheduling_endpoints(tmp_path, monkeypatch):
    # Prepare workdir and registry
    monkeypatch.setenv("MLFLOWX_WORKDIR", str(tmp_path / ".mlflowx"))
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))

    # Create a simple pipeline spec and module
    spec = tmp_path / "p.yaml"
    spec.write_text(dedent(
        """
        nodes:
          - name: a
            fn: sched_tests.sample:step_a
            outputs: [x]
        edges: []
        """
    ))
    pkg = tmp_path / "sched_tests"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "sample.py").write_text("def step_a(_):\n return {\"x\": 1}\n")

    sys.modules.pop("sched_tests.sample", None)
    sys.modules.pop("sched_tests", None)
    sys.path.insert(0, str(tmp_path))
    try:
        # Register pipeline by copying spec into workdir registry
        from mlflowx.registry import PipelineRegistry

        reg = PipelineRegistry()
        reg.register("sched-pipe", spec)

        app = create_app()
        client = TestClient(app)

        # run once
        r = client.post("/api/run", params={"name": "sched-pipe", "experiment": "sched-exp", "backend": "local"})
        assert r.status_code == 200 and r.json()["ok"] is True

        # schedule
        r = client.post(
            "/api/schedules",
            params={"name": "sched-pipe", "experiment": "sched-exp", "interval_sec": 0.05},
        )
        assert r.status_code == 200
        sid = r.json()["id"]

        time.sleep(0.16)

        # list
        r = client.get("/api/schedules")
        assert r.status_code == 200 and len(r.json()) == 1

        # delete
        r = client.delete(f"/api/schedules/{sid}")
        assert r.status_code == 200 and r.json()["ok"] is True
    finally:
        sys.path.remove(str(tmp_path))
