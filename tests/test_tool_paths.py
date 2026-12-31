"""Developer utility moves must preserve the repository-root icon output contract."""
from pathlib import Path
import shutil
import subprocess
import sys


def test_generate_icon_outputs_at_repository_root(tmp_path):
    # Run a real copy in a disposable workspace, never overwrite tracked icons.
    repo = tmp_path / "repo"
    tools = repo / "tools"
    tools.mkdir(parents=True)
    source = Path(__file__).resolve().parents[1] / "tools" / "generate_icon.py"
    script = tools / source.name
    shutil.copy2(source, script)
    subprocess.run([sys.executable, str(script)], cwd=tools, check=True, timeout=30,
                   capture_output=True)
    for name in ("app_icon.ico", "app_icon.png"):
        assert (repo / name).is_file()
        assert not (tools / name).exists()
