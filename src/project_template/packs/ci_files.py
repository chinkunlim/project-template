"""CI files of a new project: `.github/workflows/ci.yml` and `.github/dependabot.yml` (SPEC-003 R2.7, R3.4).

Purpose:
    Renders the CI workflow (framework checks, secrets in the pushed commits, dependency and license
    audits, tests under coverage, optional E2E) and the Dependabot configuration. The tools CI fetches
    with `uv run --with` are pinned in `CI_TOOLS`; actions are pinned in `stack_files.ACTION_PINS`.
"""
from __future__ import annotations

import logging
from typing import Any

from project_template.packs.stack_files import CI_HEADER, _job, uses

logger = logging.getLogger(__name__)

# CI tools fetched with `uv run --with`: pinned so a new release is a reviewed change (Dependabot bumps them)
CI_TOOLS = {"pip-audit": "2.10.1", "pip-licenses": "6.0.2", "coverage": "7.18.0"}
COVERAGE_RUN = f"uv run --with coverage=={CI_TOOLS['coverage']} coverage run --source=src -m unittest"


def _ci_setup_steps(settings: dict[str, Any]) -> list[str]:
    """Render checkout, toolchain and dependency-install steps of the CI workflow.

    Args:
        settings: Output of `project_settings()`.

    Returns:
        YAML lines (indented for the `steps:` list).
    """
    langs = settings["languages"]
    steps = [uses("actions/checkout"), "        with:",
             "          persist-credentials: false  # the token is not left in .git/config (ISSUE-080)",
             "          fetch-depth: 0  # full history for the agent audit"]
    if "python" in langs:
        steps += [
            uses("astral-sh/setup-uv", "uv installs the Python from .python-version"),
            "        with:",
            "          enable-cache: true",
            "      - name: Install Python dependencies (.venv)",
            "        run: if [ -f uv.lock ]; then uv sync --locked; else uv sync; fi",
        ]
    folders = (["."] if settings["base"] in ("node", "gas") else []) + [a for a in ("gas", "mobile") if a in settings["addons"]]
    if folders:
        steps += [
            uses("pnpm/action-setup", "pnpm version from package.json `packageManager`"),
            "        with:", f"          package_json_file: {folders[0]}/package.json",
            uses("actions/setup-node"), "        with:", "          node-version-file: .nvmrc",
        ]
        for folder in folders:
            steps += [
                f"      - name: Install Node dependencies ({folder}/node_modules)",
                f"        working-directory: {folder}",
                "        run: if [ -f pnpm-lock.yaml ]; then pnpm install --frozen-lockfile; else pnpm install; fi",
            ]
    if settings["base"] == "go":
        steps += [uses("actions/setup-go"), "        with:", '          go-version: "1.21"']
    if settings["base"] == "rust":
        steps += [uses("dtolnay/rust-toolchain")]
    return steps


def _ci_audit_steps(settings: dict[str, Any]) -> list[str]:
    """Render dependency-vulnerability and license steps (SPEC-003 R2.7).

    Args:
        settings: Output of `project_settings()`; `license_deny` lists refused license names.

    Returns:
        YAML lines.
    """
    steps = []
    if "python" in settings["languages"]:
        deny = ";".join(settings.get("license_deny") or ["AGPL"])
        steps += [
            "      - name: Dependency vulnerabilities (pip-audit)",
            f"        run: uv run --with pip-audit=={CI_TOOLS['pip-audit']} pip-audit --skip-editable",
            "      - name: Licenses (refuse [security] license_deny in .agents/project.toml)",
            f'        run: uv run --with pip-licenses=={CI_TOOLS["pip-licenses"]} pip-licenses --partial-match --fail-on "{deny}"',
        ]
    folders = (["."] if settings["base"] in ("node", "gas") else []) + [a for a in ("gas", "mobile") if a in settings["addons"]]
    for folder in folders:
        steps += [f"      - name: Dependency vulnerabilities ({folder}, pnpm audit)", f"        working-directory: {folder}",
                  "        run: pnpm audit --prod --audit-level high"]
    return steps


def _ci_secret_steps(py: str) -> list[str]:
    """Scan the pushed commits for secrets in CI too, so a scan skipped on one machine is still caught.

    Uses the framework's own `push_scan.py` (built-in rules; gitleaks when the runner has it), not a
    third-party action, so the check adds no new supply-chain dependency.

    Args:
        py: How to run Python in this project (`uv run python` or `python3`).

    Returns:
        YAML lines.
    """
    return [
        "      - name: Secrets in the pushed commits",
        "        env:",
        "          BEFORE: ${{ github.event.before || github.event.pull_request.base.sha }}",
        "        run: |",
        '          if [ -n "$BEFORE" ] && [ "$BEFORE" != "0000000000000000000000000000000000000000" ]; then RANGE="$BEFORE..HEAD";',
        '          elif git rev-parse -q --verify HEAD~1 >/dev/null; then RANGE="HEAD~1..HEAD"; else RANGE="HEAD"; fi',
        f'          {py} scripts/agentctl.py framework exec push_scan.py --range "$RANGE"',
    ]


def build_dependabot(settings: dict[str, Any]) -> str:
    """Render `.github/dependabot.yml`: weekly update PRs for GitHub Actions and the project's packages.

    Args:
        settings: Output of `project_settings()`.

    Returns:
        YAML text.
    """
    ecosystems = ["github-actions"] + (["uv"] if "python" in settings["languages"] else [])
    ecosystems += ["npm"] if settings["base"] in ("node", "gas") else []
    lines = ["# Dependabot opens a pull request when a pinned dependency or action has a new version.",
             "version: 2", "updates:"]
    for ecosystem in ecosystems:
        lines += [f"  - package-ecosystem: {ecosystem}", '    directory: "/"', "    schedule:", "      interval: weekly",
                  "    open-pull-requests-limit: 5"]
    return "\n".join(lines) + "\n"


def build_ci_workflow(settings: dict[str, Any]) -> str:
    """Render `.github/workflows/ci.yml`.

    Runs `agentctl check` (comments, layers, secrets, tree, dependencies, lint), the test
    command, and a non-blocking agent-attribution audit (human commits only warn).

    Args:
        settings: Output of `project_settings()`.

    Returns:
        YAML text.
    """
    py = "uv run python" if "python" in settings["languages"] else "python3"
    setup = _ci_setup_steps(settings)
    check = setup + [
        "      - name: Directory tree is committed and up to date",
        f"        run: {py} scripts/agentctl.py tree --check",
        "      - name: Framework checks (comments, layers, secrets, deps, lint, types)",
        f"        run: {py} scripts/agentctl.py check",
        *_ci_secret_steps(py),
        *_ci_audit_steps(settings),
        "      - name: Agent attribution audit (warning only)",
        "        continue-on-error: true",
        f"        run: {py} scripts/agentctl.py audit --verify",
    ]
    lines = CI_HEADER + _job("check", check)
    if settings["test"]:
        lines += _job("tests", setup + _ci_test_steps(settings["test"]))
    if settings.get("e2e"):
        browser = ["      - name: Browser for the E2E tests (Playwright Chromium)",
                   "        run: uv run --with playwright playwright install --with-deps chromium"] if "playwright" in settings["e2e"] else []
        lines += _job("e2e", setup + browser + ["      - name: End-to-end tests ([commands] e2e)", f"        run: {settings['e2e']}"])
    logger.debug("rendered CI workflow for base=%s", settings["base"])
    return "\n".join(lines) + "\n"


def _ci_test_steps(test: str) -> list[str]:
    """Render the test steps; Python unittest runs under coverage and is gated (SPEC-003 R3.4).

    Args:
        test: `[commands] test`.

    Returns:
        YAML lines.
    """
    if "uv run python -m unittest" not in test:
        return ["      - name: Tests", f"        run: {test}"]
    return [
        "      - name: Tests (Python under coverage)",
        f"        run: {test.replace('uv run python -m unittest', COVERAGE_RUN)}",
        "      - name: Coverage gate ([testing] coverage_min / coverage_modules in .agents/project.toml)",
        f"        run: uv run --with coverage=={CI_TOOLS['coverage']} coverage json -q -o coverage.json && python3 scripts/agentctl.py framework exec coverage_gate.py coverage.json",
    ]
