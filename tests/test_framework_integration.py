#!/usr/bin/env python3
"""Opt-in integration tests that need the network or extra tools: Expo, uv and the hub web server.

Run:
    python3 -m unittest tests.test_framework_integration -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from framework_support import (  # noqa: E402  (also isolates the tests from this machine)
    TEMPLATE_ROOT,
    run,
    scaffold_project,
    venv_version,
)


@unittest.skipUnless(os.environ.get("TEMPLATE_MOBILE_TESTS") and shutil.which("pnpm"), "set TEMPLATE_MOBILE_TESTS=1 (needs pnpm + network, ~300 MB)")
class MobileIntegrationTest(unittest.TestCase):
    """Real Expo flow: pnpm install in mobile/, type check, SDK version check, iOS + Android bundles."""

    def test_expo_flow(self) -> None:
        """A fresh `--stack mobile` project installs locally, type-checks, matches the SDK and bundles for both phones."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "phoneapp"
            scaffold_project(target, "phoneapp", stack="mobile")
            self.assertEqual(run(target, ".agents/bin/setup_env.py", "--install").returncode, 0)
            self.assertTrue((target / "mobile" / "node_modules" / ".bin" / "expo").exists(), "expo CLI is project-local")
            check = run(target, "scripts/agentctl.py", "check")
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            mobile = target / "mobile"
            self.assertIn("up to date", run(mobile, "pnpm", "exec", "expo", "install", "--check").stdout)
            for platform in ("ios", "android"):
                out = run(mobile, "pnpm", "exec", "expo", "export", "--platform", platform, "--output-dir", str(Path(tmp) / platform),
                          env={"CI": "1"})
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                self.assertTrue(list((Path(tmp) / platform).rglob("*.hbc")), f"{platform} bundle")


@unittest.skipUnless(os.environ.get("TEMPLATE_UV_TESTS") and shutil.which("uv"), "set TEMPLATE_UV_TESTS=1 (needs uv + network)")
class UvIntegrationTest(unittest.TestCase):
    """Real uv flow: lock, sync into .venv with Python 3.11, test, lint."""

    def test_uv_flow(self) -> None:
        """A fresh python project syncs, passes tests and ruff, and doctor sees Python 3.11 in .venv."""
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "uvapp"
            env = {k: v for k, v in os.environ.items() if k != "TEMPLATE_SKIP_UV_LOCK"}
            res = subprocess.run([sys.executable, str(TEMPLATE_ROOT / "scripts" / "init_project.py"), "--target", str(target), "--framework", "vendored", "--with", "web", "gas", "api", "db", "ollama", "evals"],
                                 capture_output=True, text=True, env=env)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue((target / "uv.lock").exists())
            self.assertEqual(run(target, ".agents/bin/setup_env.py", "--install").returncode, 0)
            self.assertTrue(venv_version(target).startswith("3.11"))
            for cmd in (("uv", "run", "python", "-m", "unittest", "discover", "-s", "tests"), ("uv", "run", "ruff", "check", "."),
                        ("uv", "run", "ruff", "format", "--check", "."), ("uv", "run", "mypy"), ("uv", "run", "uvapp", "--name", "Ann"),
                        ("uv", "run", "alembic", "upgrade", "head"), ("uv", "run", "alembic", "check"),
                        ("uv", "run", "python", "evals/run_evals.py")):
                out = run(target, *cmd)
                self.assertEqual(out.returncode, 0, f"{cmd}: {out.stdout}{out.stderr}")
            self.assertEqual(run(target, "scripts/agentctl.py", "check").returncode, 0)
            self.assertIn("Python 3.11", run(target, ".agents/bin/doctor.py").stdout)
            if shutil.which("pnpm"):
                self.assertTrue((target / "gas" / "node_modules" / ".bin" / "clasp").exists(), "clasp installed locally by pnpm")
                self.assertEqual(run(target / "gas", "pnpm", "test").returncode, 0)


@unittest.skipUnless(os.environ.get("TEMPLATE_UV_TESTS") and shutil.which("uv"), "set TEMPLATE_UV_TESTS=1 (needs uv + network)")
class WebUiIntegrationTest(unittest.TestCase):
    """The real scripts/web_ui.py (FastAPI via uv) and the MCP server, as agents and Open WebUI use them."""

    def test_page_api_and_mcp(self) -> None:
        """Guards, confirm, a create through the API, and MCP over HTTP and stdio."""
        import socket
        import urllib.error
        import urllib.request

        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        env = {k: v for k, v in os.environ.items() if k != "DATA_DIR"}
        server = subprocess.Popen([sys.executable, str(TEMPLATE_ROOT / "scripts" / "web_ui.py"), "--no-browser", "--port", str(port)],
                                  env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"

        def call(method: str, path: str, body: dict | None = None, headers: dict | None = None) -> tuple[int, object]:
            """Send one request.

            Args:
                method: HTTP method.
                path: Request path.
                body: JSON body.
                headers: Extra headers.

            Returns:
                Status and decoded JSON.
            """
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request(base + path, data=data, method=method, headers={"Content-Type": "application/json", **(headers or {})})
            try:
                with urllib.request.urlopen(req, timeout=60) as res:
                    return res.status, json.loads(res.read() or b"null")
            except urllib.error.HTTPError as exc:
                return exc.code, json.loads(exc.read() or b"null")

        try:
            for _ in range(240):
                try:
                    if call("GET", "/api/info")[0] == 200:
                        break
                except OSError:
                    time.sleep(0.5)
            self.assertEqual(call("GET", "/api/info", headers={"Host": "evil.example"})[0], 403)
            self.assertEqual(call("POST", "/api/data-preview", {}, headers={"Origin": "http://evil.example"})[0], 403)
            with tempfile.TemporaryDirectory() as tmp:
                parent = Path(tmp) / "projects"
                parent.mkdir()
                self.assertEqual(call("POST", "/api/registry/add", {"path": tmp, "confirm": True})[0], 400, "not a project")
                self.assertEqual(call("POST", "/api/fetch", {"root": str(parent)})[0], 400, "no project with a remote")
                body = {"name": "web made", "parent": str(parent), "stack": "generic"}
                self.assertEqual(call("POST", "/api/create", body)[0], 428, "changes need confirm")
                self.assertEqual(call("POST", "/api/create", {**body, "confirm": True})[0], 202)
                for _ in range(240):
                    job = call("GET", "/api/job")[1]
                    if job and job["state"] != "running":
                        break
                    time.sleep(0.5)
                self.assertEqual(job["state"], "done", "\n".join(job["log"]))
                client = (
                    "import asyncio, sys\nfrom mcp import Client, StdioServerParameters\n"
                    "async def main():\n"
                    f"    async with Client('{base}/mcp') as c:\n"
                    "        print(sorted(t.name for t in (await c.list_tools()).tools))\n"
                    f"        r = await c.call_tool('list_projects', {{'folder': {str(parent)!r}}})\n"
                    "        print([p['name'] for p in r.structured_content['result']])\n"
                    f"    async with Client(StdioServerParameters(command={sys.executable!r}, args=[{str(TEMPLATE_ROOT / 'scripts' / 'template_mcp.py')!r}])) as c:\n"
                    f"        r = await c.call_tool('create_project', {{'name': 'x', 'folder': {str(parent)!r}}})\n"
                    "        print(r.content[0].text.splitlines()[0])\n"
                    "asyncio.run(main())\n"
                )
                out = subprocess.run(["uv", "run", "--quiet", "--no-project", "--python", "3.11", "--with", "mcp==2.3.0", "python", "-c", client],
                                     capture_output=True, text=True, env=env, timeout=300)
                self.assertIn("create_project", out.stdout, out.stderr)
                self.assertIn("register_project", out.stdout)
                self.assertIn("refresh_remote_status", out.stdout)
                self.assertIn("['web made']", out.stdout)
                self.assertIn("Not run yet", out.stdout, "MCP changes need confirm")
                self.assertFalse((parent / "x").exists())
                self.assertEqual(call("POST", "/api/registry/add", {"path": str(parent / "web made")})[0], 428, "adding needs confirm")
        finally:
            server.terminate()
            server.wait(timeout=30)


if __name__ == "__main__":
    unittest.main()
