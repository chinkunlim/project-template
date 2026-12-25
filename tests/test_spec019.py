#!/usr/bin/env python3
"""SPEC-019: prompt injection defenses: the agents' core rule and deny list, and three code-review-guard checks."""

from __future__ import annotations

import ast
import io
import json
import logging
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "lib"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "bin"))
sys.path.insert(0, str(TEMPLATE_ROOT / ".agents" / "skills" / "code-review-guard" / "scripts"))

import agent_env  # noqa: E402
import agent_permissions  # noqa: E402
import agents_md  # noqa: E402
import guard_injection  # noqa: E402
import rule_registry  # noqa: E402
import sync_agent_adapters  # noqa: E402

logger = logging.getLogger(__name__)


class SettingsCase(unittest.TestCase):
    """A temporary project folder with an optional `.claude/settings.json`."""

    def setUp(self) -> None:
        """Create the temporary project and home folders."""
        self.tmp = Path(tempfile.mkdtemp(prefix="spec019-"))
        self.root = self.tmp / "demo"
        self.home = self.tmp / "home"
        (self.root / ".claude").mkdir(parents=True)
        self.home.mkdir()
        self.settings = self.root / ".claude" / "settings.json"

    def tearDown(self) -> None:
        """Delete the temporary folders."""
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, data: dict) -> None:
        """Write `data` as the project's settings file.

        Args:
            data: Settings content.
        """
        self.settings.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def read(self) -> dict:
        """Read the project's settings file.

        Returns:
            The parsed settings.
        """
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def sync(self) -> str:
        """Run the deny-list writer the way `agentctl sync` does.

        Returns:
            What it printed.
        """
        out = io.StringIO()
        with redirect_stdout(out):
            sync_agent_adapters.write_permissions(self.root, "demo")
        return out.getvalue()


class AgentRuleTest(unittest.TestCase):
    """R1, R5: RULE-CORE-017 reaches every agent."""

    def test_core_rule_reaches_every_agent(self) -> None:
        """@spec SPEC-019 S1: new and updated AGENTS.md, the template's own rules, and GEMINI.md carry RULE-CORE-017."""
        self.assertIn("**RULE-CORE-017**", agents_md.build_agents_md("demo", "a demo"))
        self.assertIn("RULE-CORE-017", sync_agent_adapters.extract_rules(TEMPLATE_ROOT))
        self.assertIn("RULE-CORE-017", (TEMPLATE_ROOT / "GEMINI.md").read_text(encoding="utf-8"))
        self.assertIn("@AGENTS.md", (TEMPLATE_ROOT / "CLAUDE.md").read_text(encoding="utf-8"))


class DenyListTest(SettingsCase):
    """R2, R3, R4, R11: the framework deny list in `.claude/settings.json`."""

    def test_new_settings_get_the_whole_list(self) -> None:
        """@spec SPEC-019 S2: a missing file or a file without `permissions` gets every framework deny item."""
        self.sync()
        deny = self.read()["permissions"]["deny"]
        self.assertEqual(deny, agent_permissions.framework_deny("demo"))
        self.assertIn("Read(~/.config/demo/**)", deny)
        self.assertIn("Read(.env)", deny)
        self.assertIn("Bash(sh)", deny)
        self.assertFalse(any(".env.example" in d for d in deny))
        self.assertFalse(any("|" in d for d in deny), "Claude Code splits pipes before matching (ISSUE-050)")
        self.write({"hooks": {"SessionStart": [{"hooks": [{"type": "command", "command": "echo hi"}]}]}})
        self.sync()
        data = self.read()
        self.assertEqual(data["permissions"]["deny"], agent_permissions.framework_deny("demo"))
        self.assertEqual(data["hooks"]["SessionStart"][0]["hooks"][0]["command"], "echo hi")

    def test_user_settings_are_kept(self) -> None:
        """@spec SPEC-019 S3: the user's items stay in place, nothing is duplicated, a second run changes nothing."""
        self.write({"model": "opus", "permissions": {"allow": ["Bash(uv run:*)"], "deny": ["Bash(rm -rf /)", "Read(.env)"]}})
        self.sync()
        first = self.settings.read_text(encoding="utf-8")
        data = json.loads(first)
        self.assertEqual(data["model"], "opus")
        self.assertEqual(data["permissions"]["allow"], ["Bash(uv run:*)"])
        deny = data["permissions"]["deny"]
        self.assertEqual(deny[:2], ["Bash(rm -rf /)", "Read(.env)"])
        self.assertEqual(deny.count("Read(.env)"), 1)
        self.assertTrue(set(agent_permissions.framework_deny("demo")) <= set(deny))
        self.assertEqual(self.sync(), "")
        self.assertEqual(self.settings.read_text(encoding="utf-8"), first)

    def test_unreadable_settings_are_left_alone(self) -> None:
        """@spec SPEC-019 S3: a settings file that is not JSON is never overwritten."""
        self.settings.write_text("{ not json", encoding="utf-8")
        self.sync()
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{ not json")

    def test_doctor_lists_missing_items(self) -> None:
        """@spec SPEC-019 S4: doctor names the missing deny items and points at sync; nothing when complete."""
        full = agent_permissions.framework_deny("demo")
        hooks = {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": agent_permissions.GUARD_COMMAND}]},
                                {"matcher": "mcp__.*", "hooks": [{"type": "command",
                                                                  "command": agent_permissions.MCP_GUARD_COMMAND}]},
                                {"matcher": agent_permissions.EDIT_MATCHER,
                                 "hooks": [{"type": "command", "command": agent_permissions.EDIT_GUARD_COMMAND}]}]}
        self.write({"permissions": {"deny": [d for d in full if d != "Bash(sudo *)"]}, "hooks": hooks})
        report = agent_env.agent_report(self.root, self.home)
        self.assertEqual(report["missing_deny"], ["Bash(sudo *)"])
        self.assertTrue(any("agentctl.py sync" in f for f in report["fixes"]))
        self.write({"permissions": {"deny": full}, "hooks": hooks})  # complete includes the SPEC-021 guard hook
        self.assertEqual(agent_env.agent_report(self.root, self.home)["missing_deny"], [])

    def test_overridden_allow_is_reported(self) -> None:
        """@spec SPEC-019 S12: an allow item the new deny overrides is kept and reported."""
        self.write({"permissions": {"allow": ["Read(.env)"]}})
        out = self.sync()
        data = self.read()
        self.assertEqual(data["permissions"]["allow"], ["Read(.env)"])
        self.assertIn("Read(.env)", data["permissions"]["deny"])
        self.assertIn("Read(.env)", out)

    def test_retired_items_are_replaced(self) -> None:
        """ISSUE-050: pipe patterns never match (pipes are split first); sync swaps them for Bash(sh)/Bash(bash).

        Items the framework added before and retired since are removed; the user's own items stay.
        """
        old = ["Bash(rm -rf /)", "Read(./.env)", "Read(./.env.local)", "Bash(curl * | sh)", "Bash(curl * | bash)",
               "Bash(wget * | sh)", "Bash(wget * | bash)", "Bash(sudo *)"]
        self.write({"permissions": {"deny": old}})
        out = self.sync()
        deny = self.read()["permissions"]["deny"]
        self.assertEqual(deny[0], "Bash(rm -rf /)")
        for gone in agent_permissions.RETIRED_DENY:
            self.assertNotIn(gone, deny)
        for item in ("Bash(sh)", "Bash(bash)", "Read(.env)", "Read(.env.local)", "Bash(sudo *)"):
            self.assertEqual(deny.count(item), 1, item)
        self.assertIn("Bash(curl * | sh)", out)
        self.assertEqual(agent_permissions.missing_deny(self.read(), "demo"), [])


def findings(issues: list[tuple[str, int, str]], tag: str) -> list[int]:
    """Line numbers of the findings with one tag.

    Args:
        issues: `(severity, line, message)` findings.
        tag: A tag such as `[UnsafeExec]`.

    Returns:
        The lines, in order.
    """
    return [line for _, line, msg in issues if msg.startswith(tag)]


class UntrustedHtmlTest(unittest.TestCase):
    """R6: dynamic content written as HTML."""

    def test_dynamic_html_is_found(self) -> None:
        """@spec SPEC-019 S5: innerHTML and insertAdjacentHTML with dynamic content are reported on their lines."""
        text = ('const a = 1;\nel.innerHTML = reply;\nel.insertAdjacentHTML("beforeend", `<p>${t}</p>`);\n'
                'el.innerHTML = html + `<b>${esc(a)}</b>`;\nel.innerHTML = items.map((i) => `<li>${i}</li>`).join("");\n')
        issues = guard_injection.untrusted_html_issues(text, "web/app.js")
        self.assertEqual(findings(issues, "[UntrustedHtml]"), [2, 3, 4, 5])
        self.assertTrue(all(sev == "IMPORTANT" and "RULE-SEC-040" in msg for sev, _, msg in issues))
        page = '<html><body>\n<script>\ndocument.write(location.hash);\n</script>\n</body></html>\n'
        self.assertEqual(findings(guard_injection.untrusted_html_issues(page, "web/index.html"), "[UntrustedHtml]"), [3])

    def test_safe_html_is_not_reported(self) -> None:
        """@spec SPEC-019 S6: literals, templates without ${}, escHtml(...) and safe.js itself are not reported."""
        text = ('el.innerHTML = "";\nel.innerHTML = `<hr>`;\nel.innerHTML = escHtml(t);\nel.textContent = reply;\n'
                'el.innerHTML = `<p>${esc(e.message)}</p>`;\n'
                'el.innerHTML = rows.map((r) => `<li data-id="${esc(r.id)}">${esc(r.name)}</li>`).join("") || "<li>（無）</li>";\n')
        self.assertEqual(guard_injection.untrusted_html_issues(text, "web/app.js"), [])
        self.assertEqual(guard_injection.untrusted_html_issues("box.innerHTML = html;\n", "web/static/safe.js"), [])
        self.assertEqual(guard_injection.untrusted_html_issues("x = 1\n", "web/app.py"), [])


class UnsafeExecTest(unittest.TestCase):
    """R7: dynamic code, shell commands and SQL."""

    def test_dangerous_calls_are_found(self) -> None:
        """@spec SPEC-019 S7: eval, os.system, shell=True and f-string SQL with dynamic values are reported."""
        tree = ast.parse(
            "import os, subprocess\n"
            "eval(text)\n"
            "os.system(cmd)\n"
            "subprocess.run(cmd, shell=True)\n"
            "cur.execute(f\"SELECT * FROM t WHERE n='{n}'\")\n"
            "cur.execute('SELECT * FROM t WHERE n=%s' % n)\n"
            "cur.execute('SELECT ' + col + ' FROM t')\n")
        issues = guard_injection.unsafe_exec_issues(tree)
        self.assertEqual(findings(issues, "[UnsafeExec]"), [2, 3, 4, 5, 6, 7])
        self.assertTrue(all(sev == "IMPORTANT" and "RULE-SEC-042" in msg for sev, _, msg in issues))

    def test_safe_calls_are_not_reported(self) -> None:
        """@spec SPEC-019 S8: argument lists, constant shell commands, parameterised SQL and constant eval pass."""
        tree = ast.parse(
            "import subprocess\n"
            "subprocess.run(['git', 'status'])\n"
            "subprocess.run('ls', shell=True)\n"
            "subprocess.run(cmd, shell=False)\n"
            "cur.execute('SELECT * FROM t WHERE n=?', (n,))\n"
            "eval('1+1')\n"
            "re.compile(pattern)\n")
        self.assertEqual(guard_injection.unsafe_exec_issues(tree), [])


class PromptMixTest(unittest.TestCase):
    """R8: dynamic text in a system prompt."""

    def test_dynamic_system_prompt_is_found(self) -> None:
        """@spec SPEC-019 S9: system= and a system message with dynamic text are reported; fixed text is not."""
        tree = ast.parse(
            "client.messages.create(model=m, system=f'文件：{doc}', messages=msgs)\n"
            "client.chat.completions.create(model=m, messages=[{'role': 'system', 'content': '規則：' + doc}])\n"
            "client.messages.create(model=m, system='你是助手', messages=[{'role': 'user', 'content': f'<document>{doc}</document>'}])\n"
            "ollama.chat(model=m, messages=[{'role': 'system', 'content': 'fixed'}])\n"
            "notify(system=f'{x}')\n")
        issues = guard_injection.prompt_mix_issues(tree)
        self.assertEqual(findings(issues, "[PromptMix]"), [1, 2])
        self.assertTrue(all(sev == "IMPORTANT" and "RULE-SEC-044" in msg for sev, _, msg in issues))


class AllowCommentTest(unittest.TestCase):
    """R9: an inline exception needs a reason."""

    def test_allow_needs_a_reason(self) -> None:
        """@spec SPEC-019 S10: an allow comment with a reason hides the finding; without a reason it stays and says so."""
        source = ("import subprocess\n"
                  "subprocess.run(cmd, shell=True)  # guard: allow[UnsafeExec] cmd 來自固定白名單\n"
                  "subprocess.run(cmd, shell=True)  # guard: allow[UnsafeExec]\n"
                  "subprocess.run(cmd, shell=True)  # guard: allow[PromptMix] 理由寫錯標籤\n")
        issues = guard_injection.apply_allow(guard_injection.unsafe_exec_issues(ast.parse(source)), source)
        self.assertEqual(findings(issues, "[UnsafeExec]"), [3, 4])
        self.assertIn("理由", next(msg for _, line, msg in issues if line == 3))
        js = "el.innerHTML = html;  // guard: allow[UntrustedHtml] html 已在伺服器端用 bleach 清過\n"
        self.assertEqual(guard_injection.apply_allow(guard_injection.untrusted_html_issues(js, "web/a.js"), js), [])


class RuleStatusTest(unittest.TestCase):
    """R10: rule marks, registry and lock agree."""

    def test_rules_are_marked_and_registered(self) -> None:
        """@spec SPEC-019 S11: SEC-040/042/044 name registered checks; SEC-045 and CORE-017 exist; tags map to checks."""
        doc = (TEMPLATE_ROOT / "docs" / "standards" / "security" / "prompt_injection.md").read_text(encoding="utf-8")
        marks = {"RULE-SEC-040": "review_guard:untrusted_html", "RULE-SEC-042": "review_guard:unsafe_exec",
                 "RULE-SEC-044": "review_guard:prompt_mix"}
        for rule, check in marks.items():
            line = next(x for x in doc.splitlines() if f"**{rule}**" in x)
            self.assertIn(f"[檢查：{check}]", line)
            self.assertEqual(rule_registry.CHECKS[check][0], rule)
        self.assertIn("**RULE-SEC-045**", doc)
        self.assertEqual(rule_registry.CHECKS["sync:deny"][0], "RULE-CORE-017")
        for tag, check in {"[UntrustedHtml]": "untrusted_html", "[UnsafeExec]": "unsafe_exec", "[PromptMix]": "prompt_mix"}.items():
            self.assertEqual(rule_registry.PREFIX_TO_CHECK[tag], f"review_guard:{check}")
        lock = json.loads((TEMPLATE_ROOT / "docs" / "standards" / "rules.lock.json").read_text(encoding="utf-8"))
        self.assertFalse(lock["RULE-SEC-040"]["manual"])
        self.assertFalse(lock["RULE-SEC-042"]["manual"])
        self.assertIn("RULE-SEC-045", lock)


if __name__ == "__main__":
    unittest.main()
