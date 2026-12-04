"""Tools de escrita: movidesk_ticket_update e movidesk_ticket_add_action (TOOLS.md §5 e §6).

As duas seguem o mesmo ciclo: dry_run (padrão) devolve o diff e o `expected_last_update`;
aplicar exige esse valor e relê o chamado, para não gravar sobre uma mudança de outra pessoa.
Só campos escalares e a ação nova vão no PATCH, porque a API substitui listas inteiras.
"""

from __future__ import annotations

import html
from typing import Any, Literal

from movidesk_server.errors import MovideskError, check_choice, conflict, invalid_input
from movidesk_server.format import is_closed, owner_label, service_path
from movidesk_server.models import Change, WriteActionOut, WriteOut
from movidesk_server.tools import Runtime

MAX_ACTION_CHARS = 10000
RESOLVED_WARNING = "`Resolvido` envia e-mail ao solicitante e o chamado fecha sozinho em 24 h."


def _next_step(expected: str) -> str:
    return f'Para aplicar, mostre isto ao dev e, com o ok, chame de novo com dry_run: false e expected_last_update: "{expected}".'


async def _load(rt: Runtime, ticket_number: int, dry_run: bool, expected_last_update: str | None) -> tuple[dict[str, Any], str]:
    if not dry_run and not expected_last_update:
        raise invalid_input("Para aplicar, `expected_last_update` é obrigatório.",
                            "Rode antes com dry_run: true e repasse o expected_last_update recebido.")
    ticket, route = await rt.ticket(ticket_number, fresh=not dry_run)
    if not dry_run and ticket.get("lastUpdate") != expected_last_update:
        raise conflict()
    return ticket, route


async def _after_apply(rt: Runtime, ticket_number: int, out: WriteOut, *, before_action_ids: set) -> None:
    """Relê o chamado depois do PATCH: confirma que a escrita entrou e devolve o `expected_last_update`
    novo, para que uma segunda escrita já aprovada no mesmo chamado não precise de outro dry_run."""
    out.applied = True
    rt.forget(ticket_number)
    try:
        ticket, _ = await rt.ticket(ticket_number, fresh=True)
    except MovideskError as exc:
        out.warnings.append(f"Aplicado, mas não consegui reler o chamado para conferir ({exc.code}).")
        return
    out.expected_last_update = ticket.get("lastUpdate")
    out.next_step = ("Aplicado e conferido. Se o dev já aprovou outra escrita neste chamado, use "
                     f'expected_last_update: "{out.expected_last_update}".')
    if out.action is not None:
        new_ids = [int(a["id"]) for a in ticket.get("actions") or [] if a.get("id") and a.get("id") not in before_action_ids]
        if new_ids:
            out.action_id = max(new_ids)
        else:
            out.warnings.append("A ação não apareceu no chamado ao reler. Confira com movidesk_ticket_get.")


def _looks_like_justification(status: str) -> bool:
    """As justificativas da ROZAC têm a forma `Aguardando – <motivo>` (travessão, às vezes hífen)."""
    head, sep, rest = status.partition("Aguardando")
    return not head.strip() and bool(sep) and rest.strip()[:1] in ("–", "-", "—")


def _status_changes(ticket: dict[str, Any], status: str | None, justification: str | None,
                    body: dict[str, Any], changes: list[Change], unchanged: list[str], warnings: list[str]) -> None:
    if justification is not None and not justification.strip():
        justification = None
    if justification is not None and status is None:
        raise invalid_input("`justification` só vai junto com `status` (a API exige os dois juntos).",
                            example='status: "Aguardando", justification: "Aguardando – Retorno do cliente 1"')
    if status is None:
        return
    if _looks_like_justification(status):
        # Sem isto, o dry_run mostra um diff que o dev aprova e só a API recusa ao aplicar.
        raise invalid_input(f"`{status}` é uma justificativa, não um status.",
                            "Mande o status e a justificativa em campos separados.",
                            example=f'status: "Aguardando", justification: "{status}"')
    if justification is not None and (status != "Aguardando" or not _looks_like_justification(justification)):
        # Sem isto, o motivo em texto livre ("chamado duplicado") passava no dry_run e a API recusava ao aplicar
        # com "There is no match for the Reason value entered". Cancelado e Resolvido não têm justificativa.
        example = ('status: "Aguardando", justification: "Aguardando – Retorno do cliente 1"' if status == "Aguardando"
                   else f'status: "{status}" sem justification, e o motivo no text de movidesk_ticket_add_action')
        raise invalid_input(f"`{justification}` não é justificativa de `{status}`. Só `Aguardando` tem justificativa, "
                            "e ela é um nome da lista do Movidesk (`Aguardando – <motivo>`), não texto livre.",
                            "Tire a justification. Para registrar o motivo (por exemplo, duplicado do chamado X), "
                            "use movidesk_ticket_add_action com o status e o motivo no texto da ação.",
                            example=example)
    before = (ticket.get("status"), ticket.get("justification"))
    after = (status, justification)
    if before == after or (before[0] == status and justification is None and not before[1]):
        unchanged.append("status")
        return
    body["status"] = status
    if justification is not None:
        body["justification"] = justification
    fmt = lambda s, j: f"{s} / {j}" if j else s
    changes.append(Change(field="status", before=fmt(*before), after=fmt(*after)))
    if status == "Resolvido":
        warnings.append(RESOLVED_WARNING)


async def ticket_update(
    rt: Runtime, *, ticket_number: int, status: str | None = None, justification: str | None = None,
    service_path_: str | None = None, category: str | None = None, urgency: str | None = None,
    team: str | None = None, owner: str | None = None, dry_run: bool = True, expected_last_update: str | None = None,
) -> WriteOut:
    if all(v is None for v in (status, justification, service_path_, category, urgency, team, owner)):
        raise invalid_input("Nada para mudar: informe pelo menos um campo.", example='urgency: "Alta"')
    check_choice("category", category, rt.settings.categories)
    check_choice("urgency", urgency, rt.settings.urgencies)
    ticket, _ = await _load(rt, ticket_number, dry_run, expected_last_update)

    body: dict[str, Any] = {}
    changes: list[Change] = []
    unchanged: list[str] = []
    warnings: list[str] = []
    _status_changes(ticket, status, justification, body, changes, unchanged, warnings)

    for field, value in (("category", category), ("urgency", urgency)):
        if value is None:
            continue
        if ticket.get(field) == value:
            unchanged.append(field)
        else:
            body[field] = value
            changes.append(Change(field=field, before=ticket.get(field), after=value))

    if service_path_ is not None:
        svc = await rt.directory.resolve_service(service_path_, must_be_selectable=True)
        current = service_path(ticket, rt.settings)
        if ticket.get("serviceFirstLevelId") == svc.id or current == svc.path:
            unchanged.append("service_path")
        else:
            body["serviceFirstLevelId"] = svc.id
            changes.append(Change(field="service_path", before=current, after=svc.path))

    if team is not None or owner is not None:
        await _owner_changes(rt, ticket, team, owner, body, changes, unchanged, warnings)

    out = WriteOut(applied=False, ticket_number=ticket_number, subject=ticket.get("subject"),
                   changes=changes, unchanged=unchanged, warnings=warnings)
    if not body:
        return out
    if dry_run:
        out.expected_last_update = ticket.get("lastUpdate")
        out.next_step = _next_step(out.expected_last_update or "")
        return out
    await rt.client.patch_ticket(ticket_number, body)
    await _after_apply(rt, ticket_number, out, before_action_ids=set())
    return out


async def _owner_changes(rt: Runtime, ticket: dict[str, Any], team: str | None, owner: str | None,
                         body: dict[str, Any], changes: list[Change], unchanged: list[str], warnings: list[str]) -> None:
    """A API exige `owner` e `ownerTeam` juntos, e o agente precisa ser da equipe."""
    cur_team = ticket.get("ownerTeam")
    cur_owner = ticket.get("owner") or {}
    cur_owner_id = str(cur_owner["id"]) if cur_owner.get("id") else None
    new_team = team if team is not None else cur_team

    if owner is not None:
        agent = await rt.directory.resolve_agent(owner)
        if agent.teams and new_team not in agent.teams:
            raise MovideskError(
                "OWNER_NOT_IN_TEAM", f"{agent.name} não faz parte da equipe `{new_team}`.",
                "Equipes desse agente: " + ", ".join(f"`{t}`" for t in agent.teams) + ". Escolha outra equipe ou outro agente.")
        new_owner_id, new_owner_name = agent.id, agent.name
    else:
        new_owner_id, new_owner_name = cur_owner_id, cur_owner.get("businessName")
        if cur_owner_id and new_team != cur_team:
            agent = await rt.directory.agent_by_id(cur_owner_id)
            if agent is None or (agent.teams and new_team not in agent.teams):
                new_owner_id, new_owner_name = None, None
                warnings.append(f"O agente atual ({cur_owner.get('businessName')}) sai, porque não é da equipe `{new_team}`.")

    if new_team == cur_team and new_owner_id == cur_owner_id:
        unchanged.append("owner")
        return
    body["ownerTeam"] = new_team
    body["owner"] = {"id": new_owner_id} if new_owner_id else None
    after = f"{new_team or '—'} » {new_owner_name or '—'}"
    changes.append(Change(field="owner", before=owner_label(ticket), after=after))


def to_html(text: str) -> str:
    """A API interpreta a descrição como HTML: escapa o texto e preserva as quebras de linha."""
    return html.escape(text.strip()).replace("\r\n", "\n").replace("\n", "<br>")


async def ticket_add_action(
    rt: Runtime, *, ticket_number: int, type: Literal["internal", "public"], text: str,
    status: str | None = None, justification: str | None = None,
    dry_run: bool = True, expected_last_update: str | None = None,
) -> WriteOut:
    if not text or not text.strip():
        raise invalid_input("`text` está vazio.", example='text: "Reproduzido em homologação."')
    if len(text) > MAX_ACTION_CHARS:
        raise invalid_input(f"`text` tem {len(text)} caracteres; o limite é {MAX_ACTION_CHARS}.",
                            "Resuma, ou divida em duas ações.")
    ticket, _ = await _load(rt, ticket_number, dry_run, expected_last_update)
    if is_closed(ticket):
        raise MovideskError("TICKET_CLOSED", f"O chamado {ticket_number} está `Fechado` e não aceita ação nova.",
                            f"Abra um chamado novo citando o número {ticket_number}.")

    body: dict[str, Any] = {}
    changes: list[Change] = []
    unchanged: list[str] = []
    warnings: list[str] = []
    _status_changes(ticket, status, justification, body, changes, unchanged, warnings)

    public = type == "public"
    if public:
        warnings.insert(0, "Ação pública: o solicitante recebe este texto por e-mail.")
        if ticket.get("baseStatus") == "Resolved" and status is None:
            warnings.append("O chamado está `Resolvido`: uma ação pública pode reabri-lo.")

    action: dict[str, Any] = {"type": 2 if public else 1, "description": to_html(text)}
    if rt.settings.agent_email:
        # Autoria: sem createdBy, a ação pode sair no nome de outra pessoa (D3, TOOLS.md §10).
        me = await rt.directory.resolve_agent("me")
        action["createdBy"] = {"id": me.id}
    body["actions"] = [action]

    out = WriteOut(applied=False, ticket_number=ticket_number, subject=ticket.get("subject"), changes=changes,
                   unchanged=unchanged, warnings=warnings,
                   action=WriteActionOut(type=type, text=text.strip(), visible_to_requester=public))
    if dry_run:
        out.expected_last_update = ticket.get("lastUpdate")
        out.next_step = _next_step(out.expected_last_update or "")
        return out
    before_ids = {a.get("id") for a in ticket.get("actions") or []}
    await rt.client.patch_ticket(ticket_number, body)
    await _after_apply(rt, ticket_number, out, before_action_ids=before_ids)
    return out
