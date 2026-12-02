"""movidesk_ticket_get, movidesk_ticket_search, cliente HTTP e limite de requisições."""

from __future__ import annotations

import httpx
import pytest

from movidesk_server.clients.movidesk import RateLimiter
from movidesk_server.config import Settings
from movidesk_server.errors import MovideskError
from movidesk_server.tools import Runtime, read

from conftest import TOKEN, api_dt, make_ticket

pytestmark = pytest.mark.anyio


def params_of(route):
    return route.calls.last.request.url.params


# --- cliente e limite ---------------------------------------------------------

def test_rate_limiter_blocks_and_says_how_long_to_wait():
    now = [0.0]
    lim = RateLimiter(10, 60, clock=lambda: now[0])
    for _ in range(10):
        lim.acquire()
    with pytest.raises(MovideskError) as exc:
        lim.acquire()
    assert exc.value.code == "RATE_LIMITED" and "61 s" in exc.value.render()
    now[0] = 60.0
    lim.acquire()  # janela andou


async def test_missing_token_fails_before_any_request(api):
    rt = Runtime(Settings(api_token="", base_url="https://movidesk.test/public/v1"))
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 4821, None, 3, "concise")
    assert exc.value.code == "TOKEN_MISSING"
    assert not api.calls


async def test_unauthorized_never_leaks_token_or_url(rt, api):
    api.get("/tickets").respond(401, text=f"bad token {TOKEN}")
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 4821, None, 3, "concise")
    assert exc.value.code == "UNAUTHORIZED"
    assert TOKEN not in exc.value.render() and "http" not in exc.value.render()


async def test_api_message_is_sanitized(rt, api):
    api.get("/tickets").respond(400, json={"message": f"token {TOKEN} inválido para o filtro"})
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 4821, None, 3, "concise")
    assert exc.value.code == "API_REJECTED" and TOKEN not in exc.value.render()


async def test_429_uses_retry_after(rt, api):
    api.get("/tickets").respond(429, headers={"retry-after": "120"})
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 4821, None, 3, "concise")
    assert exc.value.code == "RATE_LIMITED" and "120 s" in exc.value.render()


async def test_timeout_is_upstream_error_without_retry(rt, api):
    route = api.get("/tickets").mock(side_effect=httpx.ReadTimeout("x"))
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 4821, None, 3, "concise")
    assert exc.value.code == "UPSTREAM_ERROR" and route.call_count == 1


# --- get ------------------------------------------------------------------------

async def test_get_concise(rt, api):
    api.get("/tickets").respond(json=make_ticket())
    t = await read.ticket_get(rt, 4821, None, 3, "concise")
    assert t.service_path == "1 - Sistemas > Protheus - Módulos > FATURAMENTO"
    assert t.owner == "1 - Sistemas / ERP » Dev Eu"
    assert t.days_since_update == 3 and not t.in_history
    assert [a.action_id for a in t.actions] == [2, 1]  # mais nova primeiro, apagada fora
    assert t.actions_total == 2 and t.actions[0].type == "internal"
    assert t.requesters == ["Maria Souza <maria@rozac.com.br>"]


async def test_get_falls_back_to_history(rt, api):
    api.get("/tickets").respond(404)
    api.get("/tickets/past").respond(json=make_ticket(lastUpdate=api_dt(200)))
    t = await read.ticket_get(rt, 4821, None, 3, "concise")
    assert t.in_history and t.days_since_update == 200


async def test_get_not_found_in_both_routes(rt, api):
    api.get("/tickets").respond(200, json=[])
    api.get("/tickets/past").respond(404)
    with pytest.raises(MovideskError) as exc:
        await read.ticket_get(rt, 9999, None, 3, "concise")
    assert exc.value.code == "NOT_FOUND" and "subject_contains" in exc.value.render()


async def test_get_requires_exactly_one_identifier(rt):
    for args in ((None, None), (1, "ABC")):
        with pytest.raises(MovideskError) as exc:
            await read.ticket_get(rt, *args, 3, "concise")
        assert exc.value.code == "INVALID_INPUT"


async def test_get_truncates_long_actions_in_concise(rt, api):
    long = "x" * 2000
    api.get("/tickets").respond(json=make_ticket(actions=[
        {"id": 1, "type": 1, "description": long, "createdDate": api_dt(1), "createdBy": None}]))
    concise = await read.ticket_get(rt, 4821, None, 3, "concise")
    assert len(concise.actions[0].text) == 600 and concise.actions[0].text.endswith("…[truncado]")
    rt.forget(4821)
    detailed = await read.ticket_get(rt, 4821, None, 3, "detailed")
    assert len(detailed.actions[0].text) == 2000 and detailed.created_by == "Maria Souza"


async def test_get_reuses_cached_ticket(rt, api):
    route = api.get("/tickets").respond(json=make_ticket())
    await read.ticket_get(rt, 4821, None, 3, "concise")
    await read.ticket_get(rt, 4821, None, 3, "concise")
    assert route.call_count == 1


# --- search ---------------------------------------------------------------------

async def test_search_without_filters_is_refused(rt, api):
    with pytest.raises(MovideskError) as exc:
        await read.ticket_search(rt)
    assert exc.value.code == "INVALID_INPUT" and not api.calls


async def test_search_builds_typed_filter(rt, directory_api):
    route = directory_api.get("/tickets").respond(json=[make_ticket()])
    out = await read.ticket_search(
        rt, status=["Aguardando"], justification=["Aguardando – Retorno da TOTVS"],
        service_path="1 - Sistemas > Protheus - Módulos", order="asc")
    p = params_of(route)
    assert "status eq 'Aguardando'" in p["$filter"]
    assert "justification eq 'Aguardando – Retorno da TOTVS'" in p["$filter"]
    assert "(serviceFirstLevelId eq 11 or serviceFirstLevelId eq 12 or serviceFirstLevelId eq 13)" in p["$filter"]
    assert p["$orderby"] == "lastUpdate asc" and p["$top"] == "100"
    assert out.count == 1 and out.tickets[0].days_since_update == 3 and not out.history_included


async def test_search_owner_me_resolves_person(rt, directory_api):
    route = directory_api.get("/tickets").respond(json=[])
    await read.ticket_search(rt, status=["BACKLOG"], team=["1 - Sistemas / ERP"], owner="me",
                             order_by="created_at", order="asc", limit=3)
    p = params_of(route)
    assert "owner/id eq 'p-me'" in p["$filter"] and p["$orderby"] == "createdDate asc"


async def test_search_owner_me_without_email(api, settings):
    rt = Runtime(Settings(api_token=TOKEN, base_url=settings.base_url))
    with pytest.raises(MovideskError) as exc:
        await read.ticket_search(rt, owner="me")
    assert exc.value.code == "AGENT_EMAIL_MISSING"


async def test_search_owner_none(rt, api):
    route = api.get("/tickets").respond(json=[])
    await read.ticket_search(rt, status=["Novo"], owner="none")
    assert "owner eq null" in params_of(route)["$filter"]


async def test_search_escapes_quotes(rt, api):
    route = api.get("/tickets").respond(json=[])
    await read.ticket_search(rt, subject_contains="D'Ávila")
    assert "contains(tolower(subject), 'd''ávila')" in params_of(route)["$filter"]


async def test_search_old_date_includes_history_and_merges(rt, directory_api):
    directory_api.get("/tickets").respond(json=[make_ticket(id=5000, lastUpdate=api_dt(5))])
    past = directory_api.get("/tickets/past").respond(json=[make_ticket(id=3000, lastUpdate=api_dt(180)),
                                                           make_ticket(id=5000, lastUpdate=api_dt(5))])
    out = await read.ticket_search(rt, service_path="1 - Sistemas > Protheus - Módulos > FATURAMENTO",
                                   subject_contains="devolução", updated_after="2026-01-01")
    assert past.called and out.history_included
    assert [t.ticket_number for t in out.tickets] == [5000, 3000]  # sem duplicata, mais recente primeiro


async def test_search_recent_only_by_default(rt, api):
    api.get("/tickets").respond(json=[])
    past = api.get("/tickets/past").respond(json=[])
    out = await read.ticket_search(rt, status=["BACKLOG"])
    assert not past.called and "include_history" in out.hint


async def test_search_count_caps_at_page_and_hints(rt, api):
    api.get("/tickets").respond(json=[make_ticket(id=i) for i in range(1, 101)])
    out = await read.ticket_search(rt, status=["BACKLOG"], limit=5)
    assert out.count == "100+" and out.returned == 5 and out.has_more and "estreitar" in out.hint


async def test_search_unknown_service_suggests(rt, directory_api):
    with pytest.raises(MovideskError) as exc:
        await read.ticket_search(rt, service_path="1 - Sistemas > Protheus > FATURAMENTO")
    assert exc.value.code == "INVALID_INPUT"
    assert "1 - Sistemas > Protheus - Módulos > FATURAMENTO" in exc.value.render()


async def test_search_invalid_dates(rt):
    with pytest.raises(MovideskError):
        await read.ticket_search(rt, created_after="01/06/2026")
    with pytest.raises(MovideskError) as exc:
        await read.ticket_search(rt, created_after="2026-06-02", created_before="2026-06-01")
    assert "invertido" in exc.value.render()


async def test_search_rejects_value_outside_closed_list(rt, api):
    # Na API, um valor inexistente não é erro: volta zero chamados, como se não houvesse nenhum.
    with pytest.raises(MovideskError) as exc:
        await read.ticket_search(rt, urgency=["Alta", "Crítica"])
    assert exc.value.code == "INVALID_INPUT" and "`Crítica`" in exc.value.render() and not api.calls
