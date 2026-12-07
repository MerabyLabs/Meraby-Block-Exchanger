"""The packaged self-test can run on build machines without an OpenGL 3.3 driver."""

import json

from runtime_selftest import run_selftest


def test_selftest_without_gpu_checks_imports_data_and_shader_files(tmp_path):
    report = tmp_path / "report.json"
    code = run_selftest(str(report), require_gpu=False)
    data = json.loads(report.read_text(encoding="utf-8"))
    assert code == 0, data.get("error")
    assert data["passed"] is True
    assert data["checks"]["se1_definitions"] > 1000
    assert data["checks"]["opengl"].startswith("skipped")
