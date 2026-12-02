"""Camada MCP: tools registradas, annotations, schemas e erro como resultado com `code`."""

from __future__ import annotations

import httpx
import pytest

from movidesk_server import server as srv
from movidesk_server.clients.movidesk import MovideskClient, RateLimiter
from movidesk_server.tools import Runtime

from conftest import make_ticket

pytestmark = pytest.mark.anyio

EXPECTED = {
    "movidesk_ticket_get": {"read_only_hint": True, "open_world_hint": False},
    "movidesk_ticket_search": {"read_only_hint": True, "open_world_hint": False},
    "movidesk_ticket_update": {"read_only_hint": False, "destructive_hint": False, "idempotent_hint": True, "open_world_hint": False},
    "movidesk_ticket_add_action": {"read_only_hint": False, "destructive_hint": False, "idempotent_hint": False, "open_world_hint": True},
}


@pytest.fixture
def wired(settings, api, monkeypatch):
    rt = Runtime(settings, client=MovideskClient(settings, http=httpx.AsyncClient(), limiter=RateLimiter(100, 60)))
    monkeypatch.setattr(srv, "_runtime", rt)
    return rt


async def test_tools_contract():
    tools = {t.name: t for t in await srv.server.list_tools()}
    assert set(tools) == set(EXPECTED)
    for name, hints in EXPECTED.items():
        t = tools[name]
        assert t.output_schema and len(t.description) <= 600
        for k, v in hints.items():
            assert getattr(t.annotations, k) is v, (name, k)
    assert tools["movidesk_ticket_update"].input_schema["properties"]["dry_run"]["default"] is True


async def test_call_returns_text_and_structured(wired, api):
    api.get("/tickets").respond(json=make_ticket())
    result = await srv.server.call_tool("movidesk_ticket_get", {"ticket_number": 4821})
    assert not result.is_error
    assert result.structured_content["ticket_number"] == 4821
    assert "Chamado 4821" in result.content[0].text


async def test_error_is_tool_result_with_code(wired, api):
    api.get("/tickets").respond(404)
    api.get("/tickets/past").respond(404)
    result = await srv.server.call_tool("movidesk_ticket_get", {"ticket_number": 1})
    assert result.is_error and result.structured_content["code"] == "NOT_FOUND"
    assert "[NOT_FOUND]" in result.content[0].text


async def test_schema_violation_becomes_actionable_invalid_input(wired, api):
    # O SDK valida o schema antes da tool e devolvia o texto cru do pydantic, em inglês (Fase 8, M6).
    result = await srv.server.call_tool("movidesk_ticket_search", {"subject_contains": "NF"})
    text = result.content[0].text
    assert result.is_error and result.structured_content["code"] == "INVALID_INPUT"
    assert text.startswith("[INVALID_INPUT]") and "`subject_contains` precisa de pelo menos 3 caracteres" in text
    assert "pydantic" not in text and "NF" not in text and not api.calls


async def test_schema_violation_lists_every_field(wired, api):
    result = await srv.server.call_tool("movidesk_ticket_search", {"limit": 500, "order": "crescente"})
    text = result.content[0].text
    assert "`limit` precisa ser menor ou igual a 50" in text and "`order` aceita só" in text
