"""Configuração por variáveis de ambiente.

Segredos vêm só do ambiente (preenchido pelo `userConfig` do plugin), nunca de arquivo
versionado. Os demais valores têm default sensato e só mudam em teste ou se a API mudar.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from zoneinfo import ZoneInfo


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw.isdigit() else default


@dataclass(frozen=True)
class Settings:
    api_token: str = ""
    agent_email: str = ""
    base_url: str = "https://api.movidesk.com/public/v1"
    # Por que 15 s: a API costuma responder em < 2 s; acima disso o dev prefere o erro a esperar.
    timeout_seconds: float = 15.0
    # Limite documentado da API: 10 requisições por minuto.
    rate_limit_requests: int = 10
    rate_limit_window_seconds: int = 60
    # Chamados sem atualização há mais tempo que isto ficam em /tickets/past (TOOLS.md §10, V4).
    recent_window_days: int = 90
    # Raiz do catálogo; não aparece nos caminhos citados pelo dev.
    service_root: str = "Suporte TI - ROZAC"
    # Categorias e urgências da conta da ROZAC. A API não lista esses valores e só recusa um valor
    # inválido ao aplicar; conferir aqui faz o dry_run recusar antes de o dev aprovar um diff inaplicável.
    categories: tuple[str, ...] = ("Problema", "Demanda", "Outros")
    urgencies: tuple[str, ...] = ("Baixa", "Média", "Alta", "Urgente")
    # Quanto tempo o último GET de um chamado vale para dry_run e leitura.
    ticket_cache_seconds: int = 60
    timezone: ZoneInfo = field(default_factory=lambda: ZoneInfo("America/Sao_Paulo"))

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            api_token=os.environ.get("MOVIDESK_API_TOKEN", "").strip(),
            agent_email=os.environ.get("MOVIDESK_AGENT_EMAIL", "").strip().lower(),
            base_url=os.environ.get("MOVIDESK_BASE_URL", cls.base_url).rstrip("/"),
            recent_window_days=_int_env("MOVIDESK_RECENT_WINDOW_DAYS", cls.recent_window_days),
            service_root=os.environ.get("MOVIDESK_SERVICE_ROOT", cls.service_root),
        )
