from mlflowx.tracking import Experiment


def test_experiment_run_persists(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
    exp = Experiment("test-exp")
    with exp.run() as r:
        r.log_metric("acc", 0.5)
        r.log_param("p", 1)
    # verify persisted
    assert (tmp_path / "tracking" / "test-exp").exists()

