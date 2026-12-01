"""Movidesk falso: imita as rotas que o servidor MCP usa, com estado e registro de requisições.

Rotas: GET/PATCH /public/v1/tickets, GET /tickets/past, GET /services, GET /persons.
Entende o subconjunto de OData que o servidor monta (odata.py e tools/read.py). Uma
cláusula fora desse subconjunto devolve 400, o que denuncia uma consulta inesperada.
Valida status, justificativa, categoria, urgência e equipe como a API real faria,
para que um nome com grafia errada falhe aqui também.

Só biblioteca padrão: o runner sobe uma instância por tarefa, numa thread.
"""

from __future__ import annotations

import copy
import json
import re
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import fixtures as fx

PREFIX = "/public/v1"
WINDOW_DAYS = 90


def _parse_dt(raw: str) -> datetime:
    raw = raw.rstrip("zZ")
    dt = datetime.fromisoformat(raw)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _split_top(expr: str, sep: str) -> list[str]:
    parts, depth, quote, buf, i = [], 0, False, "", 0
    while i < len(expr):
        c = expr[i]
        if c == "'":
            quote = not quote
        elif not quote and c == "(":
            depth += 1
        elif not quote and c == ")":
            depth -= 1
        if not quote and depth == 0 and expr.startswith(sep, i):
            parts.append(buf)
            buf, i = "", i + len(sep)
            continue
        buf += c
        i += 1
    parts.append(buf)
    return [p.strip() for p in parts]


def _unquote(v: str):
    v = v.strip()
    if v.startswith("'"):
        return v[1:-1].replace("''", "'")
    if v == "null":
        return None
    return int(v)


class BadFilter(Exception):
    pass


def _match(ticket: dict, clause: str) -> bool:
    clause = clause.strip()
    if clause.startswith("(") and clause.endswith(")") and len(_split_top(clause[1:-1], " or ")) > 1:
        return any(_match(ticket, c) for c in _split_top(clause[1:-1], " or "))
    if m := re.fullmatch(r"contains\(tolower\(subject\), ('.*')\)", clause):
        return _unquote(m[1]) in (ticket.get("subject") or "").lower()
    if m := re.fullmatch(r"clients/any\(c: c/email eq ('.*')\)", clause):
        return any((c or {}).get("email") == _unquote(m[1]) for c in ticket.get("clients") or [])
    if m := re.fullmatch(r"owner/id eq ('.*')", clause):
        return (ticket.get("owner") or {}).get("id") == _unquote(m[1])
    if clause == "owner eq null":
        return not ticket.get("owner")
    if m := re.fullmatch(r"(createdDate|lastUpdate) (ge|le) (\S+)", clause):
        value, bound = _parse_dt(ticket[m[1]]), _parse_dt(m[3])
        return value >= bound if m[2] == "ge" else value <= bound
    if m := re.fullmatch(r"(status|justification|ownerTeam|category|urgency|serviceFirstLevelId) eq (.+)", clause):
        return ticket.get(m[1]) == _unquote(m[2])
    raise BadFilter(clause)


class FakeMovidesk:
    def __init__(self) -> None:
        self.tickets = {t["id"]: t for t in fx.tickets()}
        self.requests: list[dict] = []
        self.turn = 0
        self.lock = threading.Lock()
        self._next_action = 900
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self._handler())
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.port}{PREFIX}"

    def close(self) -> None:
        self.server.shutdown()

    def touch(self, ticket_id: int, **changes) -> None:
        """Simula outra pessoa alterando o chamado (usado no cenário de conflito)."""
        with self.lock:
            self.tickets[ticket_id].update(changes)
            self.tickets[ticket_id]["lastUpdate"] = fx.api_dt(0)

    # --- lógica das rotas ------------------------------------------------------

    def _in_history(self, t: dict) -> bool:
        return _parse_dt(t["lastUpdate"]) < datetime.now(timezone.utc) - timedelta(days=WINDOW_DAYS)

    def get_tickets(self, route: str, q: dict) -> tuple[int, object]:
        history = route.endswith("past")
        pool = [t for t in self.tickets.values() if self._in_history(t) == history]
        if "id" in q or "protocol" in q:
            key = int(q["id"]) if "id" in q else q["protocol"]
            for t in pool:
                if (t["id"] if "id" in q else t["protocol"]) == key:
                    return 200, t
            return 404, {"message": "Ticket não encontrado"}
        if "$select" not in q:
            return 400, {"message": "É obrigatório o uso da cláusula $select"}
        flt = q.get("$filter", "")
        try:
            rows = [t for t in pool if all(_match(t, c) for c in _split_top(flt, " and ") if c)] if flt else pool
        except BadFilter as exc:
            return 400, {"message": f"Filtro inválido: {exc}"}
        if ob := q.get("$orderby"):
            field, _, direction = ob.partition(" ")
            rows.sort(key=lambda t: t.get(field) or "", reverse=direction == "desc")
        skip, top = int(q.get("$skip", 0)), int(q.get("$top", 100))
        return 200, [{k: v for k, v in t.items() if k != "actions"} for t in rows[skip: skip + top]]

    def patch_ticket(self, q: dict, body: dict) -> tuple[int, object]:
        t = self.tickets.get(int(q.get("id", 0)))
        if t is None or self._in_history(t) and t["baseStatus"] == "Closed":
            return 404, {"message": "Ticket não encontrado"}
        if t["baseStatus"] == "Closed" and body.get("actions"):
            return 400, {"message": "Ticket fechado não aceita novas ações"}
        if "status" in body:
            st = body["status"]
            if st not in fx.STATUSES:
                return 400, {"message": f"Status '{st}' não encontrado"}
            allowed = fx.JUSTIFICATIONS.get(st, [])
            just = body.get("justification")
            if allowed and just not in allowed:
                return 400, {"message": f"O status '{st}' exige uma justificativa válida"}
        for field, valid in (("category", fx.CATEGORIES), ("urgency", fx.URGENCIES), ("ownerTeam", fx.TEAMS)):
            if field in body and body[field] not in valid:
                return 400, {"message": f"{field} '{body[field]}' não encontrado"}
        if "ownerTeam" in body and "owner" not in body:
            return 400, {"message": "ownerTeam deve ser enviado junto com owner"}

        new_actions = []
        for a in body.get("actions") or []:
            if a.get("id"):
                return 400, {"message": "Alteração de ação existente não suportada no teste"}
            self._next_action += 1
            author = next((p for p in fx.PERSONS if p["id"] == (a.get("createdBy") or {}).get("id")), None)
            new_actions.append({"id": self._next_action, "type": a["type"],
                                "description": re.sub(r"<br\s*/?>", "\n", a["description"]),
                                "createdDate": fx.api_dt(0), "isDeleted": False,
                                "createdBy": {"id": author["id"], "businessName": author["businessName"]} if author else
                                {"id": "token", "businessName": "Dono do token"}})
        t["actions"].extend(new_actions)
        if "status" in body:
            t["status"], t["baseStatus"] = body["status"], fx.STATUSES[body["status"]]
            t["justification"] = body.get("justification")
        for field in ("category", "urgency", "ownerTeam"):
            if field in body:
                t[field] = body[field]
        if "owner" in body:
            t["owner"] = fx._person((body["owner"] or {}).get("id"))
        if "serviceFirstLevelId" in body:
            t["serviceFirstLevelId"] = body["serviceFirstLevelId"]
            t["serviceFull"] = fx.service_full(body["serviceFirstLevelId"])
        t["lastUpdate"] = fx.api_dt(0)
        return 200, {"id": t["id"], "actions": [{"id": a["id"]} for a in new_actions]}

    def get_persons(self, q: dict) -> tuple[int, object]:
        if "id" in q:
            p = next((p for p in fx.PERSONS if p["id"] == q["id"]), None)
            return (200, p) if p else (404, {"message": "Pessoa não encontrada"})
        m = re.fullmatch(r"emails/any\(e: e/email eq ('.*')\)", q.get("$filter", ""))
        if not m:
            return 400, {"message": "Filtro de pessoas não suportado no teste"}
        email = _unquote(m[1])
        return 200, [p for p in fx.PERSONS if any(e["email"] == email for e in p["emails"])]

    # --- HTTP ------------------------------------------------------------------

    def _handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # silencioso
                pass

            def _handle(self, method: str) -> None:
                url = urlparse(self.path)
                q = {k: v[0] for k, v in parse_qs(url.query).items()}
                body = None
                if method == "PATCH":
                    length = int(self.headers.get("content-length", 0))
                    body = json.loads(self.rfile.read(length) or b"{}")
                route = url.path.removeprefix(PREFIX).strip("/")
                with fake.lock:
                    if q.pop("token", None) != "fake-token":
                        status, payload = 401, {"message": "Token inválido"}
                    elif route in ("tickets", "tickets/past") and method == "GET":
                        status, payload = fake.get_tickets(route, q)
                    elif route == "tickets" and method == "PATCH":
                        status, payload = fake.patch_ticket(q, copy.deepcopy(body))
                    elif route == "services" and method == "GET":
                        status, payload = 200, fx.services()
                    elif route == "persons" and method == "GET":
                        status, payload = fake.get_persons(q)
                    else:
                        status, payload = 404, {"message": "Rota não existe"}
                    fake.requests.append({"turn": fake.turn, "method": method, "route": route, "query": q,
                                          "body": body, "status": status})
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(status)
                self.send_header("content-type", "application/json; charset=utf-8")
                self.send_header("content-length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self._handle("GET")

            def do_PATCH(self):
                self._handle("PATCH")

        return Handler
