from textwrap import dedent
from typer.testing import CliRunner
from pathlib import Path

from mlflowx.cli.main import app
from mlflowx.registry import PipelineRegistry


def test_pipeline_registry_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("MLFLOWX_WORKDIR", str(tmp_path / ".mlflowx"))
    reg = PipelineRegistry()

    spec = tmp_path / "p.yaml"
    spec.write_text(dedent(
        """
        nodes:
          - name: a
            fn: m_tests.sample:step_a
            outputs: [x]
          - name: b
            fn: m_tests.sample:step_b
            outputs: [y]
        edges:
          - [a, b]
        """
    ))

    pkg = tmp_path / "m_tests"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "sample.py").write_text("def step_a(_):\n return {\"x\": 2}\n\ndef step_b(i):\n return {\"y\": i[\"x\"] + 3}\n")

    import sys
    sys.modules.pop("m_tests.sample", None)
    sys.modules.pop("m_tests", None)
    sys.path.insert(0, str(tmp_path))
    try:
        reg.register("my-pipe", spec)
        assert "my-pipe" in reg.list()
        runner = CliRunner()
        # list pipelines
        res = runner.invoke(app, ["pipeline-list"])
        assert res.exit_code == 0
        # run pipeline
        res = runner.invoke(app, ["pipeline-run", "my-pipe", "--experiment", "reg-exp"])
        assert res.exit_code == 0
    finally:
        sys.path.remove(str(tmp_path))

