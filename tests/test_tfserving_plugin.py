from mlflowx.plugins.tfserving import TFServingDeployer


def test_tfserving_deployer_mock(monkeypatch):
    payloads = []

    class DummyResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    def fake_post(url, json=None, timeout=None):
        payloads.append({"url": url, "json": json, "timeout": timeout})
        return DummyResp({"predictions": [1, 2, 3]})

    monkeypatch.setattr("requests.post", fake_post)
    d = TFServingDeployer("http://localhost:8501/v1/models/m:predict", timeout=1)
    preds = d.predict([[0, 1], [2, 3]])
    assert preds == [1, 2, 3]
    assert payloads[0]["json"] == {"instances": [[0, 1], [2, 3]]}

