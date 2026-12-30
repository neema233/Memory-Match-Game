import subprocess
import sys
from pathlib import Path


def test_core_and_storage_import_without_tkinter():
    project_root = Path(__file__).resolve().parents[1]
    script = (
        "import sys; "
        "import memory_match.core; "
        "import memory_match.storage; "
        "assert 'tkinter' not in sys.modules"
    )

    subprocess.run(
        [sys.executable, "-c", script],
        cwd=project_root,
        check=True,
        capture_output=True,
        text=True,
    )
