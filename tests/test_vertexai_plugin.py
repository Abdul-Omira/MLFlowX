from mlflowx.plugins.vertexai import VertexAIDeployer


def test_vertexai_deployer_mock(monkeypatch):
    calls = []

    class DummyResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        return DummyResp({"predictions": [3.14]})

    monkeypatch.setattr("requests.post", fake_post)
    d = VertexAIDeployer("https://example", timeout=1, auth_bearer="tok")
    out = d.predict([[1, 2]])
    assert out["predictions"] == [3.14]
    assert calls[0]["headers"]["Authorization"].startswith("Bearer ")

