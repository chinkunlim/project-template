"""Storage starter for Python projects: safe file writes and run status (SPEC-005 R1.3).

The files are copied from the template's own `adapters/storage/` (one source, tested in the
template) with a `# generated-by: project-template <version>` line. The project owns its copy:
`agentctl update` never overwrites it and only says when the template has a newer version.
"""

from __future__ import annotations

import logging
from pathlib import Path

from project_template.config.framework import FRAMEWORK_VERSION
from project_template.packs.common import write_file as _write

logger = logging.getLogger(__name__)

SOURCE_DIR = Path(__file__).resolve().parents[1] / "adapters" / "storage"
STORAGE_FILES = ("fileio.py", "run_status.py")
MARKER = "# generated-by: project-template"

PY_STORAGE_TEST = '''"""Tests for the generated storage tools (atomic writes, locks, run status)."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from {pkg}.adapters.storage import run_status  # noqa: E402
from {pkg}.adapters.storage.fileio import AlreadyRunning, RunLock, atomic_write  # noqa: E402

WRITER = """
import sys
sys.path.insert(0, {{src!r}})
from pathlib import Path
from {pkg}.adapters.storage.fileio import atomic_write, file_lock
target, tag = Path(sys.argv[1]), sys.argv[2]
for i in range(100):
    with file_lock(target, timeout=30):
        atomic_write(target, (tag + "\\\\n") * 20)
"""


class StorageTest(unittest.TestCase):
    """Two writers never mix; one run per job; silent runs are reported."""

    def setUp(self) -> None:
        """A temporary folder."""
        self.tmp = Path(tempfile.mkdtemp())

    def test_two_processes_never_mix(self) -> None:
        """Two processes writing at once leave only whole versions."""
        target = self.tmp / "state.txt"
        atomic_write(target, "x\\n" * 20)
        script = self.tmp / "writer.py"
        src = str(Path(__file__).resolve().parent.parent / "src")
        script.write_text(WRITER.format(src=src), encoding="utf-8")
        procs = [subprocess.Popen([sys.executable, str(script), str(target), tag]) for tag in ("a", "b")]
        while any(p.poll() is None for p in procs):
            lines = target.read_text(encoding="utf-8").splitlines()
            self.assertEqual((len(lines), len(set(lines))), (20, 1))
        self.assertEqual([p.returncode for p in procs], [0, 0])

    def test_one_run_per_job(self) -> None:
        """A second run of the same job fails at once."""
        with RunLock("job", self.tmp), self.assertRaises(AlreadyRunning), RunLock("job", self.tmp):
            pass

    def test_silent_run_is_stuck(self) -> None:
        """No heartbeat for too long marks a run as possibly stuck (no sleeping: the clock is passed in)."""
        now = [1000.0]
        db = self.tmp / "runs.db"
        run_status.start_run(db, run_status.RunPlan("job", interval_seconds=5), clock=lambda: now[0])
        self.assertFalse(run_status.list_runs(db, now=1015.0)[0]["stuck"])
        self.assertTrue(run_status.list_runs(db, now=1016.0)[0]["stuck"])


if __name__ == "__main__":
    unittest.main()
'''


def render_storage_file(name: str, version: str = FRAMEWORK_VERSION) -> str:
    """The template's storage module with the version marker after its docstring.

    Args:
        name: `fileio.py` or `run_status.py`.
        version: Template version written into the marker.

    Returns:
        File text for a project.
    """
    text = (SOURCE_DIR / name).read_text(encoding="utf-8")
    end = text.index('"""', 3) + 3  # end of the module docstring
    return f"{text[:end]}\n{MARKER} {version}（專案擁有；agentctl update 只提示新版，不覆蓋）{text[end:]}"


def scaffold_storage_pack(target_dir: Path, pkg: str) -> None:
    """Write `src/<pkg>/adapters/storage/` and `tests/test_storage.py`.

    Args:
        target_dir: Project root directory.
        pkg: Package name.
    """
    base = target_dir / "src" / pkg / "adapters" / "storage"
    _write(base / "__init__.py", '"""Storage adapters: safe file writes and run status (SPEC-005)."""\n')
    for name in STORAGE_FILES:
        _write(base / name, render_storage_file(name))
    _write(target_dir / "tests" / "test_storage.py", PY_STORAGE_TEST.format(pkg=pkg))
    logger.debug("storage pack written pkg=%s", pkg)
