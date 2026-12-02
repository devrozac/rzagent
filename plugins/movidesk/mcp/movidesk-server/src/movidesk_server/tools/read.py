"""Tools de leitura: movidesk_ticket_get e movidesk_ticket_search (TOOLS.md §3 e §4)."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from movidesk_server import odata
from movidesk_server.clients.movidesk import HISTORY, RECENT
from movidesk_server.errors import check_choice, invalid_input
from movidesk_server.format import ticket_out, ticket_row
from movidesk_server.models import SearchOut, TicketOut
from movidesk_server.tools import Runtime, not_found

FETCH_SIZE = 100  # uma página da API; dá a contagem sem requisição extra


async def ticket_get(rt: Runtime, ticket_number: int | None, protocol: str | None,
                     actions_limit: int, response_format: Literal["concise", "detailed"]) -> TicketOut:
    if (ticket_number is None) == (protocol is None or not protocol.strip()):
        raise invalid_input("Informe `ticket_number` ou `protocol`, um dos dois.", example="ticket_number: 4821")
    if ticket_number is not None:
        ticket, route = await rt.ticket(ticket_number)
    else:
        found = await rt.client.get_ticket(protocol=protocol.strip())
        if found is None:
            raise not_found(protocol)
        ticket, route = found
        rt.remember(ticket, route)
    return ticket_out(ticket, route, rt.settings, detailed=response_format == "detailed", actions_limit=actions_limit)


def _parse_bound(name: str, raw: str | None, tz, *, end: bool) -> datetime | None:
    """Data pura vira início (ou fim) do dia no horário de São Paulo; data e hora sem fuso, idem."""
    if not raw:
        return None
    try:
        if len(raw.strip()) == 10:
            d = date.fromisoformat(raw.strip())
            dt = datetime.combine(d, time.max if end else time.min)
        else:
            dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        raise invalid_input(f"`{name}` não é uma data ISO válida: `{raw}`.", example=f'{name}: "2026-06-01"') from None
    return dt if dt.tzinfo else dt.replace(tzinfo=tz)


async def ticket_search(
    rt: Runtime, *, status: list[str] | None = None, justification: list[str] | None = None,
    team: list[str] | None = None, owner: str | None = None, service_path: str | None = None,
    category: list[str] | None = None, urgency: list[str] | None = None, requester_email: str | None = None,
    subject_contains: str | None = None, created_after: str | None = None, created_before: str | None = None,
    updated_after: str | None = None, updated_before: str | None = None, include_history: bool = False,
    order_by: Literal["last_update", "created_at"] = "last_update", order: Literal["asc", "desc"] = "desc",
    limit: int = 20, offset: int = 0, response_format: Literal["concise", "detailed"] = "concise",
) -> SearchOut:
    tz = rt.settings.timezone
    bounds = {
        "created_after": _parse_bound("created_after", created_after, tz, end=False),
        "created_before": _parse_bound("created_before", created_before, tz, end=True),
        "updated_after": _parse_bound("updated_after", updated_after, tz, end=False),
        "updated_before": _parse_bound("updated_before", updated_before, tz, end=True),
    }
    for lo, hi in (("created_after", "created_before"), ("updated_after", "updated_before")):
        if bounds[lo] and bounds[hi] and bounds[lo] > bounds[hi]:
            raise invalid_input(f"Intervalo invertido: `{lo}` é depois de `{hi}`.")
    # Um valor fora da lista não é erro da API: devolveria zero resultados e pareceria "nenhum chamado".
    check_choice("category", category, rt.settings.categories)
    check_choice("urgency", urgency, rt.settings.urgencies)
    if subject_contains is not None and len(subject_contains.strip()) < 3:
        raise invalid_input("`subject_contains` precisa de pelo menos 3 caracteres.", example='subject_contains: "devolução"')

    clauses: list[str | None] = [
        odata.any_eq("status", status or []),
        odata.any_eq("justification", justification or []),
        odata.any_eq("ownerTeam", team or []),
        odata.any_eq("category", category or []),
        odata.any_eq("urgency", urgency or []),
    ]
    if owner:
        if owner.strip().lower() == "none":
            clauses.append("owner eq null")
        else:
            agent = await rt.directory.resolve_agent(owner)
            clauses.append(f"owner/id eq {odata.quote(agent.id)}")
    if service_path:
        svc = await rt.directory.resolve_service(service_path, must_be_selectable=False)
        clauses.append(odata.any_eq("serviceFirstLevelId", await rt.directory.subtree_ids(svc)))
    if requester_email:
        clauses.append(f"clients/any(c: c/email eq {odata.quote(requester_email.strip().lower())})")
    if subject_contains:
        clauses.append(f"contains(tolower(subject), {odata.quote(subject_contains.strip().lower())})")
    for name, field, op in (("created_after", "createdDate", "ge"), ("created_before", "createdDate", "le"),
                            ("updated_after", "lastUpdate", "ge"), ("updated_before", "lastUpdate", "le")):
        if bounds[name]:
            clauses.append(f"{field} {op} {odata.odata_datetime(bounds[name])}")

    filter_ = odata.and_all(clauses)
    if not filter_:
        raise invalid_input(
            "Busca sem filtro: listar o Movidesk inteiro gasta o limite de requisições e não responde a uma pergunta.",
            "Combine pelo menos um filtro.", 'status: ["BACKLOG"], team: ["1 - Sistemas / ERP"]')

    cutoff = datetime.now(timezone.utc) - timedelta(days=rt.settings.recent_window_days)
    history = include_history or any(b and b < cutoff for b in bounds.values())

    field = odata.ORDER_FIELDS[order_by]
    params = {"$select": odata.LIST_SELECT, "$expand": "owner($select=id,businessName)", "$filter": filter_,
              "$orderby": f"{field} {order}", "$top": FETCH_SIZE, "$skip": offset}
    rows = await rt.client.list_tickets(RECENT, params)
    full_page = len(rows) >= FETCH_SIZE
    if history:
        past = await rt.client.list_tickets(HISTORY, params)
        full_page = full_page or len(past) >= FETCH_SIZE
        seen = {r["id"] for r in rows}
        rows += [r for r in past if r["id"] not in seen]
        rows.sort(key=lambda r: r.get(field) or "", reverse=order == "desc")

    detailed = response_format == "detailed"
    page = [ticket_row(r, rt.settings, detailed=detailed) for r in rows[:limit]]
    total = len(rows)
    count: int | str = f"{offset + total}+" if full_page else offset + total

    hint = None
    if full_page:
        hint = (f"Há mais de {offset + total} chamados. Para estreitar, filtre por `team`, `status` ou `service_path`, "
                'por exemplo service_path: "1 - Sistemas > Protheus - Módulos > FATURAMENTO".')
    elif total > limit:
        hint = f"Para ver os próximos, repita com offset: {offset + limit}."
    elif total == 0:
        hint = ("Nenhum chamado. Nomes de status, justificativa, equipe, categoria e urgência precisam da grafia exata "
                "da tela" + ("." if history else "; para chamados antigos, use include_history: true."))
    return SearchOut(count=count, returned=len(page), has_more=total > limit or full_page,
                     history_included=history, tickets=page, hint=hint)
