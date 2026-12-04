"""Fixtures do pytest com HTTP mockado (respx). Nenhum teste fala com a API real."""

from __future__ import annotations

import copy
from datetime import datetime, timedelta, timezone

import httpx
import pytest
import respx

from movidesk_server.clients.movidesk import MovideskClient, RateLimiter
from movidesk_server.config import Settings
from movidesk_server.tools import Runtime

BASE = "https://movidesk.test/public/v1"
TOKEN = "tok-SECRETO-123"


def api_dt(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]


SERVICES = [
    {"id": 1, "name": "Suporte TI - ROZAC", "parentServiceId": None, "allowSelection": 3, "isActive": True},
    {"id": 10, "name": "1 - Sistemas", "parentServiceId": 1, "allowSelection": 3, "isActive": True},
    {"id": 11, "name": "Protheus - Módulos", "parentServiceId": 10, "allowSelection": 3, "isActive": True},
    {"id": 12, "name": "FATURAMENTO", "parentServiceId": 11, "allowSelection": 3, "isActive": True},
    {"id": 13, "name": "FISCAL", "parentServiceId": 11, "allowSelection": 3, "isActive": True},
    {"id": 14, "name": "Portal", "parentServiceId": 10, "allowSelection": 3, "isActive": True},
    {"id": 15, "name": "Representante", "parentServiceId": 14, "allowSelection": 3, "isActive": True},
    {"id": 30, "name": "3 - Infraestrutura", "parentServiceId": 1, "allowSelection": 3, "isActive": True},
    {"id": 31, "name": "Backups", "parentServiceId": 30, "allowSelection": 0, "isActive": True},
    {"id": 32, "name": "Recuperação de Backup", "parentServiceId": 31, "allowSelection": 3, "isActive": True},
    {"id": 99, "name": "Velho", "parentServiceId": 1, "allowSelection": 3, "isActive": False},
]

ME = {"id": "p-me", "businessName": "Dev Eu", "profileType": 1,
      "emails": [{"email": "eu@rozac.com.br"}], "teams": ["1 - Sistemas / ERP"]}
INFRA_AGENT = {"id": "p-infra", "businessName": "Infra Pessoa", "profileType": 1,
               "emails": [{"email": "infra@rozac.com.br"}], "teams": ["3 - Infra"]}


def make_ticket(**over):
    t = {
        "id": 4821, "protocol": None, "subject": "NF com CFOP errado para cliente de outro estado",
        "status": "Em atendimento", "baseStatus": "InAttendance", "justification": None,
        "category": "Problema", "urgency": "Alta", "serviceFirstLevelId": 12,
        "serviceFull": ["Suporte TI - ROZAC", "1 - Sistemas", "Protheus - Módulos", "FATURAMENTO"],
        "ownerTeam": "1 - Sistemas / ERP", "owner": {"id": "p-me", "businessName": "Dev Eu", "email": "eu@rozac.com.br"},
        "clients": [{"id": "c1", "businessName": "Maria Souza", "email": "maria@rozac.com.br",
                     "organization": {"businessName": "Comercial"}}],
        "createdBy": {"id": "c1", "businessName": "Maria Souza"},
        "createdDate": api_dt(10), "lastUpdate": api_dt(3), "resolvedIn": None, "closedIn": None,
        "actions": [
            {"id": 1, "type": 2, "description": "Abertura: a NF sai com 5102.", "createdDate": api_dt(10),
             "createdBy": {"businessName": "Maria Souza"}, "isDeleted": False},
            {"id": 2, "type": 1, "description": "Analisando gatilho C6_CF.", "createdDate": api_dt(4),
             "createdBy": {"businessName": "Dev Eu"}, "isDeleted": False},
            {"id": 3, "type": 1, "description": "apagada", "createdDate": api_dt(3.5),
             "createdBy": {"businessName": "Dev Eu"}, "isDeleted": True},
        ],
    }
    t.update(over)
    return t


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
def settings():
    return Settings(api_token=TOKEN, agent_email="eu@rozac.com.br", base_url=BASE)


@pytest.fixture
def api():
    with respx.mock(base_url=BASE, assert_all_called=False) as mock:
        yield mock


@pytest.fixture
def rt(settings, api):
    client = MovideskClient(settings, http=httpx.AsyncClient(), limiter=RateLimiter(1000, 60))
    return Runtime(settings, client=client)


@pytest.fixture
def directory_api(api):
    """Serviços e pessoas sempre disponíveis."""
    api.get("/services").respond(json=copy.deepcopy(SERVICES))

    def persons(request):
        params = request.url.params
        if "id" in params:
            found = {p["id"]: p for p in (ME, INFRA_AGENT)}.get(params["id"])
            return httpx.Response(200, json=found) if found else httpx.Response(404)
        # Como a API real: `teams` não é navegação, então $expand=teams dá 400 e a lista só vem se estiver no $select.
        expand = [e.strip() for e in params.get("$expand", "").split(",") if e.strip()]
        if "teams" in expand:
            return httpx.Response(400, json={"message": "Property 'teams' on type 'PersonApiDto' is not a "
                                             "navigation property or complex property."})
        select = {s.strip() for s in params.get("$select", "").split(",") if s.strip()}
        flt = params.get("$filter", "")
        found = [copy.deepcopy(p) for p in (ME, INFRA_AGENT) if p["emails"][0]["email"] in flt]
        for p in found:
            if select and "teams" not in select:
                p.pop("teams", None)
        return httpx.Response(200, json=found)

    api.get("/persons").mock(side_effect=persons)
    return api
