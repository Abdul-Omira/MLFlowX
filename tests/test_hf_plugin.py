import importlib
import types

from mlflowx.plugins.huggingface import HFPipeline


def test_hf_pipeline_predict_with_mock(monkeypatch):
    # Mock transformers.pipeline
    fake_mod = types.SimpleNamespace()

    def fake_pipeline(task, model=None, **kw):
        def _predict(x):
            return {"task": task, "model": model, "input": x}
        return _predict

    fake_mod.pipeline = fake_pipeline

    def fake_import(name):
        if name == "transformers":
            return fake_mod
        return importlib.import_module(name)

    monkeypatch.setattr("importlib.import_module", fake_import)

    hf = HFPipeline("sentiment-analysis", model="dummy")
    out = hf.predict("hello")
    assert out["task"] == "sentiment-analysis" and out["input"] == "hello"

