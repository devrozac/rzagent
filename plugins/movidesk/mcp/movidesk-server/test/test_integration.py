"""Integração contra a API real: confirma os pontos V1–V9 do TOOLS.md §10.

Pulados sem token. Leitura: `MOVIDESK_API_TOKEN` e `MOVIDESK_AGENT_EMAIL` no ambiente.
Escrita (V8, V9): também `MOVIDESK_TEST_TICKET`, o número de um chamado **de teste**,
porque o teste registra uma ação interna nele.

    uv run pytest test/test_integration.py -v

Cada teste gasta 1–3 requisições; rodar o arquivo inteiro cabe no limite de 10 por minuto.
"""

from __future__ import annotations

import os

import pytest

from movidesk_server.config import Settings
from movidesk_server.tools import Runtime, read, write

pytestmark = [
    pytest.mark.anyio,
    pytest.mark.skipif(not os.environ.get("MOVIDESK_API_TOKEN"), reason="sem MOVIDESK_API_TOKEN"),
]


@pytest.fixture
def real():
    return Runtime(Settings.from_env())


async def test_v1_v6_owner_me(real):
    out = await read.ticket_search(real, owner="me", limit=1)
    assert isinstance(out.count, (int, str))


async def test_v2_subject_contains(real):
    await read.ticket_search(real, subject_contains="protheus", limit=1)


async def test_v3_service_path_branch(real):
    await read.ticket_search(real, service_path="1 - Sistemas > Protheus - Módulos", limit=1)


async def test_v4_history_window(real):
    out = await read.ticket_search(real, updated_before="2026-01-01", include_history=True, limit=1)
    assert out.history_included


@pytest.mark.skipif(not os.environ.get("MOVIDESK_TEST_TICKET"), reason="sem MOVIDESK_TEST_TICKET")
async def test_v8_v9_internal_action_keeps_history(real):
    number = int(os.environ["MOVIDESK_TEST_TICKET"])
    before = await read.ticket_get(real, number, None, 0, "concise")
    dry = await write.ticket_add_action(real, ticket_number=number, type="internal", text="Teste de integração do MCP movidesk.")
    await write.ticket_add_action(real, ticket_number=number, type="internal", text="Teste de integração do MCP movidesk.",
                                  dry_run=False, expected_last_update=dry.expected_last_update)
    after = await read.ticket_get(real, number, None, 1, "concise")
    assert after.actions_total == before.actions_total + 1, "V8: o PATCH substituiu o histórico de ações"
    print("V9 autor da ação:", after.actions[0].author)
