import importlib
import types

from mlflowx.plugins.onnxruntime import ORTModel


def test_onnxruntime_predict_with_mock(monkeypatch):
    # Build fake onnxruntime module
    class FakeSession:
        def __init__(self, path, sess_options=None, providers=None):
            self.path = path
            self.providers = providers

        def run(self, _outputs, inputs):
            # echo back inputs keys for predictability
            return [inputs]

    fake_mod = types.SimpleNamespace(
        InferenceSession=FakeSession,
        SessionOptions=lambda: object(),
    )

    def fake_import(name):
        if name == "onnxruntime":
            return fake_mod
        return importlib.import_module(name)

    monkeypatch.setattr("importlib.import_module", fake_import)

    ort = ORTModel("/tmp/model.onnx", providers=["CPUExecutionProvider"])
    out = ort.predict({"input": [1, 2, 3]})
    assert isinstance(out, list) and out[0]["input"] == [1, 2, 3]

