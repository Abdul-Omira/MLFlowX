from types import SimpleNamespace
from mlflowx.plugins.registry import PluginRegistry


def test_load_entrypoints_with_monkeypatch(monkeypatch):
    reg = PluginRegistry()

    class DummyEP:
        def __init__(self, name, obj):
            self.name = name
            self._obj = obj

        def load(self):
            return self._obj

    class DummyEPs:
        def __init__(self, items):
            self._items = items

        def select(self, group):
            return self._items

    def fake_entry_points():
        return DummyEPs([DummyEP("hello", lambda **k: "world")])

    monkeypatch.setattr("importlib.metadata.entry_points", fake_entry_points)
    loaded = reg.load_entrypoints()
    assert loaded == 1
    assert reg.create("hello") == "world"

