"""movidesk_ticket_update e movidesk_ticket_add_action: dry_run, conflito, corpo do PATCH."""

from __future__ import annotations

import json

import httpx
import pytest
from conftest import make_ticket

from movidesk_server.errors import MovideskError
from movidesk_server.tools import write

pytestmark = pytest.mark.anyio


def patch_body(route):
    return json.loads(route.calls.last.request.content)


# --- update ---------------------------------------------------------------------

async def test_update_dry_run_shows_diff_without_patch(rt, directory_api):
    ticket = make_ticket(status="Novo", category=None, urgency=None, serviceFirstLevelId=None, serviceFull=[],
                         ownerTeam=None, owner=None)
    directory_api.get("/tickets").respond(json=ticket)
    patch = directory_api.patch("/tickets").respond(200)
    out = await write.ticket_update(rt, ticket_number=4821, service_path_="1 - Sistemas > Portal > Representante",
                                    category="Problema", urgency="Urgente", team="1 - Sistemas / ERP")
    assert not out.applied and not patch.called
    assert {c.field for c in out.changes} == {"service_path", "category", "urgency", "owner"}
    assert out.expected_last_update == ticket["lastUpdate"] and "dry_run: false" in out.next_step


async def test_update_apply_requires_expected_last_update(rt, api):
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, urgency="Baixa", dry_run=False)
    assert exc.value.code == "INVALID_INPUT" and not api.calls


async def test_update_apply_sends_only_scalars_and_rereads(rt, directory_api):
    ticket = make_ticket()
    get = directory_api.get("/tickets").respond(json=ticket)
    patch = directory_api.patch("/tickets").respond(200)
    dry = await write.ticket_update(rt, ticket_number=4821, urgency="Urgente",
                                    service_path_="1 - Sistemas > Protheus - Módulos > FISCAL")
    out = await write.ticket_update(rt, ticket_number=4821, urgency="Urgente",
                                    service_path_="1 - Sistemas > Protheus - Módulos > FISCAL",
                                    dry_run=False, expected_last_update=dry.expected_last_update)
    assert out.applied and get.call_count == 3  # aplicar relê antes (sem cache) e depois (conferência)
    assert out.expected_last_update and "Aplicado e conferido" in out.next_step
    assert patch_body(patch) == {"urgency": "Urgente", "serviceFirstLevelId": 13}
    assert patch.calls.last.request.url.params["id"] == "4821"


async def test_update_conflict_when_ticket_changed(rt, api):
    api.get("/tickets").respond(json=make_ticket())
    patch = api.patch("/tickets").respond(200)
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, urgency="Baixa", dry_run=False,
                                  expected_last_update="2020-01-01T00:00:00.000")
    assert exc.value.code == "CONFLICT" and not patch.called


async def test_update_nothing_changes_skips_patch(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())
    patch = directory_api.patch("/tickets").respond(200)
    out = await write.ticket_update(rt, ticket_number=4821, urgency="Alta", category="Problema",
                                    service_path_="1 - Sistemas > Protheus - Módulos > FATURAMENTO")
    assert out.changes == [] and set(out.unchanged) == {"urgency", "category", "service_path"}
    assert out.expected_last_update is None and not patch.called


async def test_update_status_needs_status_for_justification(rt, api):
    api.get("/tickets").respond(json=make_ticket())
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, justification="Aguardando – Retorno do cliente 1")
    assert exc.value.code == "INVALID_INPUT"


@pytest.mark.parametrize("status", ["Aguardando – Retorno do cliente 1", "Aguardando - Retorno da TOTVS"])
async def test_status_with_justification_shape_is_rejected_in_dry_run(rt, api, status):
    api.get("/tickets").respond(json=make_ticket())
    patch = api.patch("/tickets").respond(200)
    for call in (lambda: write.ticket_update(rt, ticket_number=4821, status=status),
                 lambda: write.ticket_add_action(rt, ticket_number=4821, type="public", text="Pode confirmar?",
                                                 status=status)):
        with pytest.raises(MovideskError) as exc:
            await call()
        assert exc.value.code == "INVALID_INPUT" and 'status: "Aguardando"' in str(exc.value)
    assert not patch.called


@pytest.mark.parametrize(("status", "justification"), [
    ("Cancelado", "Todos os chamados tratam do mesmo assunto."),   # o caso real: motivo no campo errado
    ("Resolvido", "Aguardando – Retorno do cliente 1"),            # justificativa de Aguardando em outro status
    ("Aguardando", "esperando o usuário responder"),               # texto livre em vez do nome da lista
])
async def test_invalid_justification_is_rejected_in_dry_run(rt, api, status, justification):
    api.get("/tickets").respond(json=make_ticket())
    patch = api.patch("/tickets").respond(200)
    for call in (lambda: write.ticket_update(rt, ticket_number=4821, status=status, justification=justification),
                 lambda: write.ticket_add_action(rt, ticket_number=4821, type="internal", text="Duplicado.",
                                                 status=status, justification=justification)):
        with pytest.raises(MovideskError) as exc:
            await call()
        assert exc.value.code == "INVALID_INPUT" and "movidesk_ticket_add_action" in str(exc.value)
    assert not patch.called


async def test_cancel_without_justification_sends_only_status(rt, api):
    api.get("/tickets").respond(json=make_ticket(status="Novo"))
    patch = api.patch("/tickets").respond(200)
    dry = await write.ticket_update(rt, ticket_number=4821, status="Cancelado", justification="  ")  # vazio = sem
    assert [(c.before, c.after) for c in dry.changes] == [("Novo", "Cancelado")]
    await write.ticket_update(rt, ticket_number=4821, status="Cancelado", dry_run=False,
                              expected_last_update=dry.expected_last_update)
    assert patch_body(patch) == {"status": "Cancelado"}


async def test_update_resolvido_warns(rt, api):
    api.get("/tickets").respond(json=make_ticket())
    out = await write.ticket_update(rt, ticket_number=4821, status="Resolvido")
    assert any("24 h" in w for w in out.warnings)


async def test_update_rejects_grouping_service(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, service_path_="3 - Infraestrutura > Backups")
    assert "Recuperação de Backup" in exc.value.render()


async def test_update_team_change_drops_owner_outside_team(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())
    patch = directory_api.patch("/tickets").respond(200)
    dry = await write.ticket_update(rt, ticket_number=4821, team="3 - Infra")
    assert any("sai" in w for w in dry.warnings)
    await write.ticket_update(rt, ticket_number=4821, team="3 - Infra", dry_run=False,
                              expected_last_update=dry.expected_last_update)
    assert patch_body(patch) == {"ownerTeam": "3 - Infra", "owner": None}


async def test_update_owner_not_in_team(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, owner="infra@rozac.com.br")
    assert exc.value.code == "OWNER_NOT_IN_TEAM" and "3 - Infra" in exc.value.render()


async def test_update_owner_me_sends_owner_and_team(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket(owner=None))
    patch = directory_api.patch("/tickets").respond(200)
    dry = await write.ticket_update(rt, ticket_number=4821, owner="me")
    await write.ticket_update(rt, ticket_number=4821, owner="me", dry_run=False,
                              expected_last_update=dry.expected_last_update)
    assert patch_body(patch) == {"ownerTeam": "1 - Sistemas / ERP", "owner": {"id": "p-me"}}


# --- add_action -----------------------------------------------------------------

async def test_add_action_public_with_status_in_one_patch(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())
    patch = directory_api.patch("/tickets").respond(200)
    kwargs = {"ticket_number": 4821, "type": "public", "text": "Olá Maria,\nisso ocorre só com clientes de SP? <obrigado>",
              "status": "Aguardando", "justification": "Aguardando – Retorno do cliente 1"}
    dry = await write.ticket_add_action(rt, **kwargs)
    assert dry.action.visible_to_requester and any("e-mail" in w for w in dry.warnings) and not patch.called
    out = await write.ticket_add_action(rt, **kwargs, dry_run=False, expected_last_update=dry.expected_last_update)
    body = patch_body(patch)
    assert out.applied
    assert set(body) == {"status", "justification", "actions"}  # nenhuma outra lista
    assert body["actions"] == [{"type": 2, "createdBy": {"id": "p-me"},
                                "description": "Olá Maria,<br>isso ocorre só com clientes de SP? &lt;obrigado&gt;"}]


async def test_add_action_internal_without_agent_email(api, settings):
    from movidesk_server.clients.movidesk import MovideskClient, RateLimiter
    from movidesk_server.config import Settings
    from movidesk_server.tools import Runtime
    s = Settings(api_token=settings.api_token, base_url=settings.base_url)
    rt = Runtime(s, client=MovideskClient(s, http=httpx.AsyncClient(), limiter=RateLimiter(100, 60)))
    before = make_ticket()
    after = make_ticket(lastUpdate="2026-12-01T10:00:00.000", actions=before["actions"] + [
        {"id": 8, "type": 1, "description": "Reproduzido.", "createdDate": "2026-12-01T10:00:00.000"}])
    api.get("/tickets").mock(side_effect=[httpx.Response(200, json=before), httpx.Response(200, json=before),
                                          httpx.Response(200, json=after)])
    patch = api.patch("/tickets").respond(200)
    dry = await write.ticket_add_action(rt, ticket_number=4821, type="internal", text="Reproduzido.")
    out = await write.ticket_add_action(rt, ticket_number=4821, type="internal", text="Reproduzido.",
                                        dry_run=False, expected_last_update=dry.expected_last_update)
    assert patch_body(patch) == {"actions": [{"type": 1, "description": "Reproduzido."}]}
    assert out.action_id == 8 and not out.action.visible_to_requester
    assert out.expected_last_update == "2026-12-01T10:00:00.000"  # pronto para uma 2ª escrita aprovada


async def test_add_action_warns_when_action_not_found_after_apply(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket())  # a releitura não traz a ação nova
    directory_api.patch("/tickets").respond(200)
    dry = await write.ticket_add_action(rt, ticket_number=4821, type="internal", text="x")
    out = await write.ticket_add_action(rt, ticket_number=4821, type="internal", text="x", dry_run=False,
                                        expected_last_update=dry.expected_last_update)
    assert out.applied and out.action_id is None and any("não apareceu" in w for w in out.warnings)


async def test_add_action_on_closed_ticket(rt, api):
    api.get("/tickets").respond(json=make_ticket(status="Fechado", baseStatus="Closed"))
    with pytest.raises(MovideskError) as exc:
        await write.ticket_add_action(rt, ticket_number=4821, type="internal", text="x")
    assert exc.value.code == "TICKET_CLOSED"


async def test_add_action_public_on_resolved_warns_reopen(rt, directory_api):
    directory_api.get("/tickets").respond(json=make_ticket(status="Resolvido", baseStatus="Resolved"))
    out = await write.ticket_add_action(rt, ticket_number=4821, type="public", text="Mais um detalhe")
    assert any("reabri" in w for w in out.warnings)


async def test_add_action_text_limits(rt, api):
    for text in ("   ", "x" * 10001):
        with pytest.raises(MovideskError) as exc:
            await write.ticket_add_action(rt, ticket_number=4821, type="internal", text=text)
        assert exc.value.code == "INVALID_INPUT"
    assert not api.calls


@pytest.mark.parametrize("field,value", [("urgency", "Crítica"), ("urgency", "alta"), ("category", "Incidente")])
async def test_update_rejects_value_outside_closed_list_in_dry_run(rt, api, field, value):
    # Sem isto, o dry_run mostra um diff com o valor inválido e só a API recusa ao aplicar (Fase 8, H4).
    with pytest.raises(MovideskError) as exc:
        await write.ticket_update(rt, ticket_number=4821, **{field: value})
    assert exc.value.code == "INVALID_INPUT" and not api.calls
    assert "`Urgente`" in exc.value.render() if field == "urgency" else "`Problema`" in exc.value.render()
