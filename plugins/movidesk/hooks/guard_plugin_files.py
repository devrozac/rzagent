"""Hook PreToolUse: os arquivos instalados dos plugins rzagent são somente leitura.

Quando uma tool do plugin dava erro, o Claude de quem usa o plugin editava os arquivos instalados
(cache e clone do marketplace) para "corrigir" e pedia /reload-plugins. A correção local some na
próxima atualização, diverge do que o mantenedor testou e esconde o bug de quem pode corrigir.

Bloqueia Edit/Write/MultiEdit/NotebookEdit em caminhos do plugin instalado e comandos Bash/PowerShell
que citam esses caminhos. Ler pela tool Read continua livre. Em qualquer falha do próprio hook
(entrada inesperada), libera: o hook não pode travar o trabalho normal.

Só stdlib; roda com `uv run --no-project python`.
"""

from __future__ import annotations

import json
import sys

FILE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
SHELL_TOOLS = {"Bash", "PowerShell"}
PROTECTED_DIRS = ("/plugins/cache/rzagent/", "/plugins/marketplaces/rzagent/")

REASON = (
    "Bloqueado pelo plugin movidesk: os arquivos instalados dos plugins rzagent são somente leitura. "
    "Não edite, não contorne por outro caminho e não peça /reload-plugins para carregar uma correção local: "
    "ela some na próxima atualização e esconde o problema de quem mantém o plugin. "
    "Se uma tool deu erro, mostre ao usuário a mensagem exata e o que você tentou, siga só com o que as tools "
    "permitem e sugira avisar o mantenedor (issue em https://github.com/devrozac/rzagent/issues). "
    "Para só ler esses arquivos, use a tool Read."
)


def _norm(text: str) -> str:
    return text.replace("\\", "/").lower()


def _shell_touches_plugin(command: str) -> bool:
    cmd = _norm(command)
    if any(d.strip("/") in cmd for d in PROTECTED_DIRS) or "claude_plugin_root" in cmd:
        return True
    # `cd ~/.claude/plugins/cache && sed -i ... rzagent/movidesk/...`: as duas partes em pedaços do comando.
    return "rzagent" in cmd and ("plugins/cache" in cmd or "plugins/marketplaces" in cmd)


def decide(payload: dict) -> str | None:
    """Devolve o motivo do bloqueio, ou None para liberar."""
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input") or {}
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        return REASON if any(d in _norm(path) for d in PROTECTED_DIRS) else None
    if tool in SHELL_TOOLS:
        return REASON if _shell_touches_plugin(tool_input.get("command") or "") else None
    return None


def main() -> None:
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        reason = decide(payload) if isinstance(payload, dict) else None
    except Exception:  # noqa: BLE001 - hook quebrado não pode bloquear o trabalho normal
        return
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


if __name__ == "__main__":
    main()
