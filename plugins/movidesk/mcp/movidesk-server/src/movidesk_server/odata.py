"""Monta $filter/$select/$orderby a partir de filtros tipados.

O modelo nunca escreve OData: só a tool monta a consulta, com aspas escapadas,
o que evita filtro quebrado e injeção de cláusulas.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timezone

# Campos escalares da listagem; a API exige $select e não lista ações.
LIST_SELECT = ",".join([  # noqa: FLY002 (um campo por item fica mais legível)
    "id", "protocol", "subject", "status", "baseStatus", "justification", "category", "urgency",
    "serviceFirstLevelId", "serviceFull", "ownerTeam", "createdDate", "lastUpdate",
])
ORDER_FIELDS = {"last_update": "lastUpdate", "created_at": "createdDate"}


def quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def any_eq(field: str, values: Iterable[str | int]) -> str | None:
    clauses = [f"{field} eq {v if isinstance(v, int) else quote(v)}" for v in values]
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else "(" + " or ".join(clauses) + ")"


def odata_datetime(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.00z")


def and_all(clauses: Iterable[str | None]) -> str:
    return " and ".join(c for c in clauses if c)
