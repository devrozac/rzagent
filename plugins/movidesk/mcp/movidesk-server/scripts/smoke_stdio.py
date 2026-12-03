"""Smoke test pelo protocolo: sobe o servidor via stdio, descobre as tools e chama uma.

Executar: uv run python scripts/smoke_stdio.py
Sem MOVIDESK_API_TOKEN, a chamada deve voltar como erro TOKEN_MISSING (nenhuma requisição à API).
"""

import asyncio
import os
import sys

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def main() -> int:
    # As mensagens têm "→" e acentos; o console do Windows (cp1252) quebraria o print.
    sys.stdout.reconfigure(encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("MOVIDESK_")}
    params = StdioServerParameters(command=sys.executable, args=["-m", "movidesk_server"], env=env)
    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        disc = await session.discover()
        print("servidor:", disc.model_dump(exclude_none=True).get("server_info") or disc.model_dump(exclude_none=True).keys())
        tools = await session.list_tools()
        print("tools:", [t.name for t in tools.tools])
        result = await session.call_tool("movidesk_ticket_get", {"ticket_number": 4821})
        print("is_error:", result.is_error, "| structured:", result.structured_content)
    structured = result.structured_content if isinstance(result.structured_content, dict) else {}
    if result.is_error and structured.get("code") == "TOKEN_MISSING":
        print("OK: TOKEN_MISSING, como esperado")
        return 0
    print("FALHOU: a chamada deveria voltar como erro TOKEN_MISSING", file=sys.stderr)
    return 1


sys.exit(asyncio.run(main()))
