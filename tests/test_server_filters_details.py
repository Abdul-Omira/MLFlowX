from fastapi.testclient import TestClient
from mlflowx.server import create_app
from mlflowx.tracking import Experiment
import json
import time


def test_runs_filter_and_detail(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
    exp = Experiment("web-exp")
    with exp.run() as r1:
        r1.set_tag("env", "prod")
        r1.log_metric("acc", 0.1)
    with exp.run() as r2:
        r2.set_tag("env", "staging")
        r2.log_metric("acc", 0.2)

    app = create_app()
    client = TestClient(app)

    # filter by tag
    res = client.get("/runs/web-exp?tag=env")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 2  # both have tag key present

    # limit parameter
    res = client.get("/runs/web-exp?limit=1")
    assert res.status_code == 200
    assert len(res.json()) == 1

    # detail endpoint
    rid = data[0]["run_id"]
    res = client.get(f"/run/web-exp/{rid}")
    assert res.status_code == 200
    detail = res.json()
    assert detail["run_id"] == rid

    # server-side filtering by run_id substring
    sub = rid[-4:]
    res = client.get(f"/runs/web-exp?run_id_substr={sub}")
    assert res.status_code == 200
    assert any(x["run_id"].endswith(sub) for x in res.json())

    # pagination endpoint
    res = client.get("/runs_page/web-exp?page=1&page_size=1&tag_eq=env=prod")
    assert res.status_code == 200
    data = res.json()
    assert data["page_size"] == 1 and data["total"] >= 1 and len(data["items"]) == 1

    # compact export
    res = client.get("/export/compact/web-exp")
    assert res.status_code == 200
    comp = res.json()
    assert isinstance(comp, list) and "metric.acc" in comp[0]

    # CSV export
    res = client.get("/export/csv/web-exp")
    assert res.status_code == 200
    assert "text/csv" in res.headers.get("content-type", "")
    assert "experiment,run_id,started_at" in res.text.splitlines()[0]
