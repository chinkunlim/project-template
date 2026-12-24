"""`pyproject.toml` of a new Python project, with the tool-checked ruff rules (SPEC-010 R1).

Kept apart from the other Python templates so each file stays one subject and under 500 lines.
`python_pack.build_pyproject()` fills the `{placeholders}`.
"""

from __future__ import annotations

PYPROJECT_TEMPLATE = '''[project]
name = {dist_json}
version = "0.1.0"
description = {description_json}
readme = "README.md"
requires-python = ">={python_version}"
dependencies = {deps_toml}  # add with `uv add <package>` (never `pip install`)

[project.scripts]
{dist} = "{pkg}.entrypoints.cli:main"{server}

[dependency-groups]
dev = {dev_toml}  # add with `uv add --dev <package>`

[build-system]
requires = ["setuptools>=68.0"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.uv]
# Use uv's own downloaded Python (see .python-version), never the system / Homebrew one
python-preference = "only-managed"

[tool.ruff]
line-length = 110
target-version = "py311"
src = ["src", "tests"]
# Framework-managed files (updated by `agentctl update`) and non-Python folders are not linted here
extend-exclude = ["scripts", ".agents", "gas", "web", "legacy", "data"]

[tool.ruff.lint]
# Rules checked by the tool instead of the agent's memory (SPEC-010 R1; see docs/standards rule tags):
# BLE001/S110/S112/E722 swallowed errors, DTZ naive datetimes, T20 print outside entrypoints,
# SLF001 private members of other modules, S1xx-S6xx the security subset.
select = ["E", "F", "W", "I", "B", "BLE001", "S110", "S112", "E722", "DTZ", "T20", "SLF001",
          "S105", "S106", "S107", "S301", "S506", "S602", "S608", "G004"]
ignore = ["DTZ011"]  # `date.today()` is fine for local calendar dates; stored times must carry a time zone

[tool.ruff.lint.per-file-ignores]
"src/*/entrypoints/**" = ["T20"]  # entrypoints print results for the user
"evals/**" = ["T20"]  # the eval runner is a command-line report (SPEC-022 S1)
"tests/**" = ["S", "SLF001", "T20", "DTZ"]  # fixture secrets, internals, naive datetimes on purpose

[tool.mypy]
python_version = "{python_version}"
files = ["src"]
mypy_path = "src"
strict = true
'''
