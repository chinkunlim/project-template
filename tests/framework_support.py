"""Shared setup for the template's end-to-end tests (split out of test_framework.py, third review).

Importing this module isolates the tests from the user's machine (git identity, registry, DATA_DIR,
no background git maintenance) and provides the helpers the test modules share.
"""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent  # tests/ is one level below the template
sys.path.insert(0, str(TEMPLATE_ROOT / "src"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import review_guard  # noqa: E402

from project_template.services.scaffold import scaffold_project  # noqa: E402

__all__ = ["GIT_ENV", "HAS_NODE", "PY_CMD", "TEMPLATE_ROOT", "git_log_body", "make_flask_project", "make_old_project",
           "review_guard", "run", "scaffold_project", "urllib_quote", "venv_version"]



# Deterministic git identity so commits work on any machine / CI
GIT_ENV = {
    "GIT_AUTHOR_NAME": "Template Test", "GIT_AUTHOR_EMAIL": "test@example.com",
    "GIT_COMMITTER_NAME": "Template Test", "GIT_COMMITTER_EMAIL": "test@example.com",
}
os.environ.update(GIT_ENV)
# No detached `git maintenance` / `gc --auto` after commits: a background repack can still be writing
# `.git/objects` while a temporary project is being deleted ("Directory not empty: 'objects'")
os.environ.update({"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false",
                   "GIT_CONFIG_KEY_1": "gc.auto", "GIT_CONFIG_VALUE_1": "0"})
os.environ["TEMPLATE_NO_REGISTRY"] = "1"  # tests never add their temporary projects to the user's registry
_REGISTRY_HOME = tempfile.TemporaryDirectory(prefix="template-test-registry-")
os.environ["TEMPLATE_REGISTRY_FILE"] = str(Path(_REGISTRY_HOME.name) / "projects.json")  # and never read it either
os.environ["TEMPLATE_SKIP_UV_LOCK"] = "1"  # unit tests stay offline; see UvIntegrationTest for the real uv flow
_DATA_HOME = tempfile.TemporaryDirectory(prefix="template-test-data-")
os.environ["DATA_DIR"] = _DATA_HOME.name  # tests never write into the user's real ~/project-data
os.environ["TEMPLATE_DATA_DIR"] = str(Path(_DATA_HOME.name) / "template")  # nor the template's own logs
HAS_NODE = shutil.which("node") is not None
PY_CMD = shlex.quote(sys.executable)  # for shell command strings: the path may contain spaces (e.g. "01 project_template/.venv")
for _var in ("AI_AGENT_NAME", "CLAUDECODE", "GEMINI_CLI", "CURSOR_TRACE_ID", "WINDSURF_SESSION"):
    os.environ.pop(_var, None)




def run(cwd: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a command in `cwd` and capture its output.

    Args:
        cwd: Working directory.
        *args: Command and arguments; a leading `.py` path or `-m` runs with the current Python.
        env: Extra environment variables.

    Returns:
        The completed process.
    """
    cmd = [sys.executable, *args] if args[0].endswith(".py") or args[0] == "-m" else list(args)
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, env={**os.environ, **(env or {})})


def git_log_body(cwd: Path) -> str:
    """Return the full message of the latest commit.

    Args:
        cwd: Repository root.

    Returns:
        Commit message text.
    """
    return run(cwd, "git", "log", "-1", "--pretty=format:%B").stdout


def make_old_project(base: Path) -> Path:
    """Create a small "old" git project (no docstrings, env reads outside config, pip requirements).

    Args:
        base: Folder to create it in.

    Returns:
        Path of the old project.
    """
    old = base / "old_shop"
    (old / "tests").mkdir(parents=True)
    files = {
        "requirements.txt": "requests>=2.31\n",
        "app.py": "import os\nfrom utils import price_with_tax\n\ndef main():\n    print(price_with_tax(100, float(os.environ.get('TAX_RATE', '0.05'))))\n",
        "utils.py": "def price_with_tax(price, rate):\n    return round(price * (1 + rate), 2)\n",
        "tests/test_utils.py": "from utils import price_with_tax\n\ndef test_tax():\n    assert price_with_tax(100, 0.05) == 105.0\n",
        ".env.example": "TAX_RATE=\nSHOP_API_KEY=\n",
        "credentials.json": "{}\n",
        "README.md": "# Old Shop\n",
    }
    (old / "data" / "input").mkdir(parents=True)
    (old / "data" / "input" / "catalog.pdf").write_bytes(b"%PDF-1.4 fake")
    for rel, content in files.items():
        (old / rel).write_text(content, encoding="utf-8")
    run(old, "git", "init", "-q", "-b", "main")
    run(old, "git", "add", "-A")
    run(old, "git", "commit", "-qm", "init shop")
    return old


def make_flask_project(base: Path) -> Path:
    """Create an old Flask + Flask-SQLAlchemy git project.

    Args:
        base: Folder to create it in.

    Returns:
        Path of the old project.
    """
    old = base / "old_flask"
    for folder in ("templates", "migrations/versions"):
        (old / folder).mkdir(parents=True)
    files = {
        "requirements.txt": "flask==3.0.0\nflask-sqlalchemy==3.1.1\nflask-migrate==4.0.5\n",
        "app.py": "from flask import Flask, jsonify\n\napp = Flask(__name__)\n\n@app.route('/items')\ndef items():\n    return jsonify([])\n",
        "models.py": "from flask_sqlalchemy import SQLAlchemy\n\ndb = SQLAlchemy()\n\nclass Item(db.Model):\n    id = db.Column(db.Integer, primary_key=True)\n",
        "templates/index.html": "<html></html>\n",
        "migrations/versions/abc123_items.py": "revision = 'abc123'\n",
    }
    for rel, content in files.items():
        (old / rel).write_text(content, encoding="utf-8")
    run(old, "git", "init", "-q", "-b", "main")
    run(old, "git", "add", "-A")
    run(old, "git", "commit", "-qm", "flask app")
    return old


def venv_version(root: Path) -> str:
    """Read the Python version recorded in a project's `.venv/pyvenv.cfg`.

    Args:
        root: Project root.

    Returns:
        Version string, or an empty string when missing.
    """
    cfg = root / ".venv" / "pyvenv.cfg"
    lines = cfg.read_text(encoding="utf-8").splitlines() if cfg.exists() else []
    return next((ln.split("=", 1)[1].strip() for ln in lines if ln.split("=")[0].strip() in ("version_info", "version")), "")


def urllib_quote(text: str) -> str:
    """Percent-encode a query value.

    Args:
        text: Value to encode.

    Returns:
        Encoded text.
    """
    import urllib.parse

    return urllib.parse.quote(text)
