import importlib
import types
import io

from mlflowx.plugins.sagemaker import SageMakerDeployer


def test_sagemaker_deployer_predict_mock(monkeypatch):
    class DummyBody(io.BytesIO):
        pass

    class DummyClient:
        def __init__(self, *a, **k):
            pass

        def invoke_endpoint(self, EndpointName=None, Body=None, ContentType=None):
            return {"Body": DummyBody(b'{"predictions": [42]}')}

    class DummySession:
        def __init__(self, region_name=None):
            self.region_name = region_name

        def client(self, name):
            assert name == "sagemaker-runtime"
            return DummyClient()

    fake_boto3 = types.SimpleNamespace(session=types.SimpleNamespace(Session=DummySession))

    def fake_import(name):
        if name == "boto3":
            return fake_boto3
        return importlib.import_module(name)

    monkeypatch.setattr("importlib.import_module", fake_import)

    d = SageMakerDeployer(endpoint_name="ep", region="us-east-1")
    out = d.predict({"x": 1})
    assert out["predictions"] == [42]

