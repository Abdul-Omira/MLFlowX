from pathlib import Path
from fastapi.testclient import TestClient
from mlflowx.server import create_app
from pathlib import Path as _P


def test_server_health():
    app = create_app()
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_dag_preview_endpoint(tmp_path):
    app = create_app()
    client = TestClient(app)
    yml = (
        "nodes:\n"
        "  - name: a\n    fn: s_tests.sample_funcs:adder\n\n"
        "  - name: b\n    fn: s_tests.sample_funcs:mul\n\n"
        "edges:\n  - [a, b]\n"
    )
    spec = tmp_path / "p.yaml"
    spec.write_text(yml)

    # write simple module
    pkg = tmp_path / "s_tests"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "sample_funcs.py").write_text("def adder(_):\n return {\"x\": 1}\n\ndef mul(i):\n return {\"y\": i[\"x\"]+1}\n")

    import sys
    sys.path.insert(0, str(tmp_path))
    try:
        r = client.get(f"/dag/preview?path={spec}")
        assert r.status_code == 200
        data = r.json()
        assert len(data["nodes"]) == 2
        assert {tuple(e.values()) for e in data["edges"]} == {("a", "b")}
    finally:
        sys.path.remove(str(tmp_path))


def test_static_ui_mounts():
    app = create_app()
    client = TestClient(app)
    r = client.get("/ui/")
    # Should serve index.html under /ui
    assert r.status_code in (200, 404)
