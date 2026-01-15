from mlflowx.plugins.torchserve import TorchServeDeployer


def test_torchserve_deployer_mock(monkeypatch):
    calls = []

    class DummyResp:
        def __init__(self, data):
            self._data = data

        def raise_for_status(self):
            return None

        def json(self):
            return self._data

    def fake_post(url, json=None, timeout=None):
        calls.append({"url": url, "json": json, "timeout": timeout})
        return DummyResp({"ok": True, "sum": sum(json.get("values", []))})

    monkeypatch.setattr("requests.post", fake_post)
    d = TorchServeDeployer("http://localhost:8080/predictions/model", timeout=1)
    out = d.predict({"values": [1, 2, 3]})
    assert out["ok"] is True and out["sum"] == 6
    assert calls[0]["json"]["values"] == [1, 2, 3]

