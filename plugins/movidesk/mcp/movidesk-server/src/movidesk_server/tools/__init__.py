"""Lógica das tools, separada do registro no MCP (server.py) para poder testar sem protocolo."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from movidesk_server.clients.movidesk import MovideskClient
from movidesk_server.config import Settings
from movidesk_server.directory import Directory
from movidesk_server.errors import MovideskError


class Runtime:
    """Estado de uma sessão do servidor: cliente, catálogo em cache e último GET de cada chamado."""

    def __init__(self, settings: Settings, client: MovideskClient | None = None,
                 clock: Callable[[], float] = time.monotonic) -> None:
        self.settings = settings
        self.client = client or MovideskClient(settings)
        self.directory = Directory(self.client)
        self.clock = clock
        self._tickets: dict[int, tuple[float, dict[str, Any], str]] = {}

    async def ticket(self, ticket_number: int, *, fresh: bool = False) -> tuple[dict[str, Any], str]:
        """Lê o chamado; reaproveita o último GET por alguns segundos, exceto quando `fresh`.

        Antes de aplicar uma escrita, `fresh` é obrigatório: o diff precisa ser comparado
        com o estado real, não com um cache.
        """
        cached = self._tickets.get(ticket_number)
        if cached and not fresh and self.clock() - cached[0] < self.settings.ticket_cache_seconds:
            return cached[1], cached[2]
        found = await self.client.get_ticket(ticket_number=ticket_number)
        if found is None:
            raise not_found(ticket_number)
        self.remember(found[0], found[1])
        return found

    def remember(self, ticket: dict[str, Any], route: str) -> None:
        self._tickets[int(ticket["id"])] = (self.clock(), ticket, route)

    def forget(self, ticket_number: int) -> None:
        self._tickets.pop(ticket_number, None)


def not_found(ref: int | str) -> MovideskError:
    return MovideskError(
        "NOT_FOUND", f"O chamado {ref} não existe no Movidesk (procurado nos recentes e no histórico).",
        "Confira o número. Se só souber o assunto, use movidesk_ticket_search com subject_contains.",
        'subject_contains: "nota de devolução"')
