from pathlib import Path
from typer.testing import CliRunner

from mlflowx.cli.main import app
from textwrap import dedent


def test_new_spec_scaffolds_file(tmp_path):
    runner = CliRunner()
    dest = tmp_path / "pipe.yaml"
    result = runner.invoke(app, ["new-spec", str(dest)])
    assert result.exit_code == 0
    assert dest.exists()


def test_run_spec_executes(tmp_path, monkeypatch):
    # create simple spec + module
    spec = tmp_path / "p.yaml"
    spec.write_text(dedent(
        """
        nodes:
          - name: a
            fn: c_tests.sample:step_a
            outputs: [x]
          - name: b
            fn: c_tests.sample:step_b
            outputs: [y]
        edges:
          - [a, b]
        """
    ))
    pkg = tmp_path / "c_tests"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "sample.py").write_text("def step_a(_):\n return {\"x\": 3}\n\ndef step_b(i):\n return {\"y\": i[\"x\"] * 2}\n")

    import sys
    sys.modules.pop("c_tests.sample", None)
    sys.modules.pop("c_tests", None)
    sys.path.insert(0, str(tmp_path))
    try:
        monkeypatch.setenv("MLFLOWX_TRACKING_DIR", str(tmp_path / "tracking"))
        runner = CliRunner()
        result = runner.invoke(app, ["run-spec", str(spec), "--experiment", "cli-exp"])
        assert result.exit_code == 0
    finally:
        sys.path.remove(str(tmp_path))
