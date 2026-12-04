"""Hook `hooks/guard_plugin_files.py` do plugin: bloqueia editar os arquivos instalados."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parents[3] / "hooks" / "guard_plugin_files.py"
_spec = importlib.util.spec_from_file_location("guard_plugin_files", HOOK)
guard = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(guard)

CACHE = r"C:\Users\fulano\.claude\plugins\cache\rzagent\movidesk\0.1.1"


@pytest.mark.parametrize(("tool", "tool_input"), [
    ("Edit", {"file_path": CACHE + r"\mcp\movidesk-server\src\movidesk_server\tools\write.py"}),
    ("Write", {"file_path": "/home/fulano/.claude/plugins/cache/rzagent/movidesk/0.1.1/skills/x/SKILL.md"}),
    ("MultiEdit", {"file_path": "/home/fulano/.claude/plugins/marketplaces/rzagent/plugins/movidesk/README.md"}),
    ("NotebookEdit", {"notebook_path": CACHE + r"\nb.ipynb"}),
    ("Bash", {"command": f"sed -i 's/a/b/' '{CACHE}/hooks/guard_plugin_files.py'"}),
    ("Bash", {"command": "cd ~/.claude/plugins/cache && rm -rf rzagent/movidesk"}),
    ("PowerShell", {"command": f"Set-Content -Path '{CACHE}\\x.py' -Value ''"}),
    ("Bash", {"command": 'echo x > "$CLAUDE_PLUGIN_ROOT/x.py"'}),
])
def test_blocks_plugin_files(tool, tool_input):
    assert guard.decide({"tool_name": tool, "tool_input": tool_input}) == guard.REASON


@pytest.mark.parametrize(("tool", "tool_input"), [
    ("Edit", {"file_path": r"C:\devrozac\github\rzcagent\plugins\movidesk\mcp\movidesk-server\src\x.py"}),
    ("Write", {"file_path": "/home/fulano/.claude/settings.json"}),
    ("Edit", {"file_path": "/home/fulano/.claude/plugins/cache/outro/plugin/x.py"}),
    ("Bash", {"command": "claude plugin update movidesk@rzagent"}),
    ("Bash", {"command": "git status"}),
    ("Read", {"file_path": CACHE + r"\skills\handling-movidesk-tickets\references\status.md"}),
])
def test_allows_everything_else(tool, tool_input):
    assert guard.decide({"tool_name": tool, "tool_input": tool_input}) is None


def run_hook(stdin: bytes) -> str:
    return subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, check=True).stdout.decode()


def test_cli_prints_deny_json():
    payload = {"hook_event_name": "PreToolUse", "tool_name": "Edit", "tool_input": {"file_path": CACHE + r"\x.py"}}
    out = json.loads(run_hook(json.dumps(payload).encode()))["hookSpecificOutput"]
    assert out["permissionDecision"] == "deny" and "somente leitura" in out["permissionDecisionReason"]


@pytest.mark.parametrize("stdin", [b"", b"nao e json", b"[]", json.dumps({"tool_name": "Bash"}).encode()])
def test_cli_allows_on_unexpected_input(stdin):
    assert run_hook(stdin) == ""
