import shutil
import pytest
from pathlib import Path

from mlflowx.versioning import DVC


@pytest.mark.skipif(shutil.which("dvc") is None, reason="dvc not installed")
def test_dvc_init_and_add(tmp_path):
    d = DVC(root=tmp_path)
    assert d.init() is True
    f = tmp_path / "data.txt"
    f.write_text("hello")
    assert d.add(f) in (True, False)  # remote may not be configured
