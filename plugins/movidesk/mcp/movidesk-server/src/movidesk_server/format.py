"""Converte o JSON da API nos modelos de saída e no texto Markdown curto que o modelo lê."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from movidesk_server.config import Settings
from movidesk_server.models import ActionOut, SearchOut, TicketOut, TicketRow, WriteOut

CONCISE_ACTION_CHARS = 600
DETAILED_ACTION_CHARS = 4000
DETAILED_BUDGET_CHARS = 25000
TRUNC = "…[truncado]"


def parse_api_datetime(raw: str | None) -> datetime | None:
    """A API devolve UTC sem fuso (`2026-11-28T17:05:12.123`)."""
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def local(raw: str | None, settings: Settings) -> str | None:
    dt = parse_api_datetime(raw)
    return dt.astimezone(settings.timezone).strftime("%Y-%m-%d %H:%M") if dt else None


def days_since(raw: str | None, now: datetime | None = None) -> int | None:
    dt = parse_api_datetime(raw)
    if dt is None:
        return None
    return max(0, ((now or datetime.now(timezone.utc)) - dt).days)


def truncate(text: str | None, limit: int) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - len(TRUNC)].rstrip() + TRUNC


def service_path(ticket: dict[str, Any], settings: Settings) -> str | None:
    full = [s for s in (ticket.get("serviceFull") or []) if s]
    if full and full[0] == settings.service_root:
        full = full[1:]
    return " > ".join(full) or None


def owner_label(ticket: dict[str, Any]) -> str | None:
    team = ticket.get("ownerTeam")
    owner = ticket.get("owner") or {}
    agent = owner.get("businessName") if isinstance(owner, dict) else None
    if not team and not agent:
        return None
    return f"{team or '—'} » {agent or '—'}"


def person_label(p: dict[str, Any] | None, with_org: bool = False) -> str | None:
    if not p:
        return None
    name = p.get("businessName") or ""
    email = p.get("email")
    label = f"{name} <{email}>" if email else name
    org = (p.get("organization") or {}).get("businessName") if with_org else None
    return f"{label} ({org})" if org else (label or None)


def is_closed(ticket: dict[str, Any]) -> bool:
    return ticket.get("baseStatus") == "Closed"


def ticket_out(ticket: dict[str, Any], route: str, settings: Settings, *, detailed: bool, actions_limit: int) -> TicketOut:
    actions = [a for a in (ticket.get("actions") or []) if not a.get("isDeleted")]
    actions.sort(key=lambda a: a.get("createdDate") or "", reverse=True)

    def action(a: dict[str, Any], limit: int) -> ActionOut:
        return ActionOut(
            action_id=a.get("id"), type="public" if a.get("type") == 2 else "internal",
            author=person_label(a.get("createdBy")), created_at=local(a.get("createdDate"), settings),
            text=truncate(a.get("description"), limit))

    if detailed:
        out_actions, used = [], 0
        for a in actions:
            item = action(a, DETAILED_ACTION_CHARS)
            if used + len(item.text) > DETAILED_BUDGET_CHARS:
                item.text = "(texto omitido para caber na resposta; leia com actions_limit em concise)"
            used += len(item.text)
            out_actions.append(item)
    else:
        out_actions = [action(a, CONCISE_ACTION_CHARS) for a in actions[:actions_limit]]

    out = TicketOut(
        ticket_number=int(ticket["id"]), protocol=ticket.get("protocol"), subject=ticket.get("subject"),
        status=ticket.get("status"), justification=ticket.get("justification"), base_status=ticket.get("baseStatus"),
        service_path=service_path(ticket, settings), category=ticket.get("category"), urgency=ticket.get("urgency"),
        owner=owner_label(ticket),
        requesters=[x for x in (person_label(c, with_org=detailed) for c in ticket.get("clients") or []) if x],
        created_at=local(ticket.get("createdDate"), settings), last_update=local(ticket.get("lastUpdate"), settings),
        days_since_update=days_since(ticket.get("lastUpdate")), is_closed=is_closed(ticket),
        in_history=route.endswith("past"), actions=out_actions, actions_total=len(actions),
    )
    if detailed:
        out.created_by = person_label(ticket.get("createdBy"))
        out.resolved_at = local(ticket.get("resolvedIn"), settings)
        out.closed_at = local(ticket.get("closedIn"), settings)
    return out


def ticket_row(ticket: dict[str, Any], settings: Settings, *, detailed: bool) -> TicketRow:
    row = TicketRow(
        ticket_number=int(ticket["id"]), subject=truncate(ticket.get("subject"), 80),
        status=ticket.get("status"), justification=ticket.get("justification"),
        service_path=service_path(ticket, settings), owner=owner_label(ticket),
        days_since_update=days_since(ticket.get("lastUpdate")),
        # Sempre presente: sem ela, uma lista ordenada pela abertura não mostra o critério da ordem.
        created_at=local(ticket.get("createdDate"), settings),
    )
    if detailed:
        row.subject = ticket.get("subject")
        row.category, row.urgency = ticket.get("category"), ticket.get("urgency")
        row.last_update = local(ticket.get("lastUpdate"), settings)
    return row


# --- texto para o modelo ------------------------------------------------------

def _status(status: str | None, justification: str | None) -> str:
    return f"`{status}` / `{justification}`" if justification else f"`{status}`"


def ticket_text(t: TicketOut) -> str:
    lines = [
        f"## Chamado {t.ticket_number}: {t.subject}",
        f"- Status: {_status(t.status, t.justification)}" + (" (Fechado: não aceita ação nova)" if t.is_closed else ""),
        f"- Serviço: `{t.service_path}` · Categoria: {t.category} · Urgência: {t.urgency}",
        f"- Responsável: {t.owner or '—'}",
        f"- Solicitante: {', '.join(t.requesters) or '—'}",
        f"- Aberto: {t.created_at} · Última atualização: {t.last_update} ({t.days_since_update} dias)",
    ]
    if t.created_by or t.resolved_at or t.closed_at:
        lines.append(f"- Criado por: {t.created_by or '—'} · Resolvido: {t.resolved_at or '—'} · Fechado: {t.closed_at or '—'}")
    lines.append(f"\n### Ações ({len(t.actions)} de {t.actions_total}, da mais nova para a mais antiga)")
    for a in t.actions:
        kind = "pública" if a.type == "public" else "interna"
        lines.append(f"- [{a.created_at}] {kind}, {a.author or '—'}: {a.text}")
    return "\n".join(lines)


def search_text(s: SearchOut) -> str:
    head = f"{s.count} chamado(s); mostrando {s.returned}" + (" (inclui histórico)" if s.history_included else "")
    lines = [head]
    for r in s.tickets:
        extra = f" · {r.category} · {r.urgency}" if r.category or r.urgency else ""
        lines.append(f"- {r.ticket_number} · {r.subject} · {_status(r.status, r.justification)} · "
                     f"`{r.service_path}` · {r.owner or '—'} · aberto em {r.created_at} · "
                     f"{r.days_since_update} dias sem atualização{extra}")
    if s.hint:
        lines.append(s.hint)
    return "\n".join(lines)


def write_text(w: WriteOut) -> str:
    head = "Aplicado" if w.applied else "Prévia (dry_run): nada foi alterado ainda"
    lines = [f"{head}: chamado {w.ticket_number} — {w.subject}"]
    for c in w.changes:
        lines.append(f"- {c.field}: {c.before or '—'} → {c.after or '—'}")
    if w.unchanged:
        lines.append(f"- Sem mudança (já estavam assim): {', '.join(w.unchanged)}")
    if w.action:
        kind = "pública (o solicitante recebe por e-mail)" if w.action.visible_to_requester else "interna"
        lines.append(f"- Ação {kind}:\n\n{w.action.text}\n")
    if not w.changes and not w.action:
        lines.append("- Nada a mudar.")
    lines += [f"- Atenção: {x}" for x in w.warnings]
    if w.next_step:
        lines.append(w.next_step)
    return "\n".join(lines)
