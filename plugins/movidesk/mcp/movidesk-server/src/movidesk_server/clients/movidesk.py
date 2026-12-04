"""Cliente HTTP da API do Movidesk (/tickets, /tickets/past, /services, /persons).

Regras que valem para todas as chamadas, e o porquê:
- Sem retry automático: três falhas seguidas bloqueiam o token por 60 s, depois 120 s e 300 s.
- Limite local de requisições: recusa antes de a API recusar, para não acumular falhas.
- A URL nunca vai para log nem para erro, porque o token está na query string.
"""

from __future__ import annotations

import json
import sys
import time
from collections import deque
from collections.abc import Callable
from typing import Any

import httpx

from movidesk_server.config import Settings
from movidesk_server.errors import MovideskError, rate_limited, token_missing

RECENT = "tickets"
HISTORY = "tickets/past"


def log(event: str, **fields: Any) -> None:
    """Log estruturado em stderr (stdout é do protocolo MCP). Só metadados, nunca URL ou texto de chamado."""
    print(json.dumps({"event": event, **fields}), file=sys.stderr, flush=True)


class RateLimiter:
    """Janela deslizante: no máximo `limit` requisições em `window` segundos."""

    def __init__(self, limit: int, window: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self.calls: deque[float] = deque()

    def acquire(self) -> None:
        now = self.clock()
        while self.calls and now - self.calls[0] >= self.window:
            self.calls.popleft()
        if len(self.calls) >= self.limit:
            wait = int(self.window - (now - self.calls[0])) + 1
            raise rate_limited(wait)
        self.calls.append(now)


class MovideskClient:
    def __init__(self, settings: Settings, http: httpx.AsyncClient | None = None,
                 limiter: RateLimiter | None = None) -> None:
        self.settings = settings
        self.http = http or httpx.AsyncClient(timeout=settings.timeout_seconds)
        self.limiter = limiter or RateLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds)

    async def _request(self, method: str, route: str, params: dict[str, Any] | None = None,
                       body: dict[str, Any] | None = None, not_found_ok: bool = False) -> Any:
        if not self.settings.api_token:
            raise token_missing()
        self.limiter.acquire()
        query = {"token": self.settings.api_token, **(params or {})}
        started = time.monotonic()
        try:
            resp = await self.http.request(method, f"{self.settings.base_url}/{route}", params=query, json=body)
        except httpx.TimeoutException:
            log("movidesk_request", method=method, route=route, outcome="timeout")
            raise self._upstream(method, "O Movidesk não respondeu a tempo.") from None
        except httpx.HTTPError as exc:
            log("movidesk_request", method=method, route=route, outcome="network_error", error=type(exc).__name__)
            raise self._upstream(method, "Falha de rede ao falar com o Movidesk.") from None
        log("movidesk_request", method=method, route=route, status=resp.status_code,
            ms=int((time.monotonic() - started) * 1000))

        if resp.status_code in (401, 403):
            raise MovideskError(
                "UNAUTHORIZED", "O Movidesk recusou o token (inválido ou revogado).",
                "Gere outro token no Movidesk e atualize em /plugin → movidesk → Token da API.")
        if resp.status_code == 404 and not_found_ok:
            return None
        if resp.status_code == 429:
            retry = resp.headers.get("retry-after", "")
            raise rate_limited(int(retry) if retry.isdigit() else 60)
        if 400 <= resp.status_code < 500:
            raise MovideskError(
                "API_REJECTED", f"O Movidesk recusou a operação: {self._api_message(resp)}",
                "Confira a grafia exata dos nomes (status, justificativa, equipe, categoria, urgência) e se o status exige justificativa.")
        if resp.status_code >= 500:
            raise self._upstream(method, f"O Movidesk respondeu com erro {resp.status_code}.")
        if not resp.content or not resp.content.strip():
            return None
        try:
            return resp.json()
        except ValueError:
            raise self._upstream(method, "O Movidesk devolveu uma resposta inválida.") from None

    def _api_message(self, resp: httpx.Response) -> str:
        try:
            data = resp.json()
            msg = data.get("message") or data.get("Message") or json.dumps(data, ensure_ascii=False) if isinstance(data, dict) else str(data)
        except ValueError:
            msg = resp.text
        msg = (msg or f"HTTP {resp.status_code}").replace(self.settings.api_token, "***")
        return msg[:500]

    @staticmethod
    def _upstream(method: str, what: str) -> MovideskError:
        if method == "PATCH":
            todo = "Pode ter sido aplicado ou não: confira com movidesk_ticket_get antes de repetir."
        else:
            todo = "Tente de novo em alguns minutos. Nada foi alterado."
        return MovideskError("UPSTREAM_ERROR", what, todo)

    # --- chamados -------------------------------------------------------------

    async def get_ticket(self, ticket_number: int | None = None, protocol: str | None = None) -> tuple[dict[str, Any], str] | None:
        """Procura em /tickets e depois em /tickets/past. Devolve (chamado, rota) ou None."""
        params = {"id": ticket_number} if ticket_number is not None else {"protocol": protocol}
        for route in (RECENT, HISTORY):
            data = await self._request("GET", route, params, not_found_ok=True)
            if isinstance(data, list):
                data = data[0] if data else None
            if isinstance(data, dict) and data.get("id") is not None:
                return data, route
        return None

    async def list_tickets(self, route: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        data = await self._request("GET", route, params)
        return data if isinstance(data, list) else []

    async def patch_ticket(self, ticket_number: int, body: dict[str, Any]) -> Any:
        return await self._request("PATCH", RECENT, {"id": ticket_number}, body=body)

    # --- leitura interna de Serviços e Pessoas (decisão C1) ------------------

    async def list_services(self) -> list[dict[str, Any]]:
        data = await self._request("GET", "services", {})
        return data if isinstance(data, list) else []

    async def find_person_by_email(self, email: str) -> dict[str, Any] | None:
        escaped = email.replace("'", "''")
        data = await self._request("GET", "persons", {
            # `teams` é lista de nomes (escalar), não navegação: vai no $select. Com $expand a API devolve 400.
            "$select": "id,businessName,profileType,teams",
            "$filter": f"emails/any(e: e/email eq '{escaped}')",
            "$expand": "emails",
        })
        return data[0] if isinstance(data, list) and data else None

    async def get_person(self, person_id: str) -> dict[str, Any] | None:
        data = await self._request("GET", "persons", {"id": person_id}, not_found_ok=True)
        return data if isinstance(data, dict) else None
