"""Catálogo de serviços e agentes, lidos por dentro do servidor (decisão C1) e guardados em memória.

A API só grava serviço e responsável por id, enquanto o dev e a skill falam em caminho
completo e e-mail. Este módulo faz a conversão. Lê cada coisa uma vez por sessão,
porque o limite de 10 requisições por minuto não comporta reler a cada chamada.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from typing import Any

from movidesk_server.clients.movidesk import MovideskClient
from movidesk_server.errors import agent_email_missing, invalid_input

SEP = " > "


@dataclass
class Service:
    id: int
    name: str
    parent_id: int | None
    selectable: bool
    path: str = ""
    children: list[int] = field(default_factory=list)


@dataclass
class Agent:
    id: str
    name: str
    teams: list[str]


def normalize_path(path: str) -> str:
    """Aceita `>` ou `›` com espaços variados; compara sem diferenciar maiúsculas."""
    parts = [p.strip() for p in path.replace("›", ">").split(">")]
    return SEP.join(p for p in parts if p)


def _team_names(raw: Any) -> list[str]:
    names = []
    for t in raw or []:
        name = t if isinstance(t, str) else (t.get("businessName") or t.get("name") if isinstance(t, dict) else None)
        if name:
            names.append(name)
    return names


class Directory:
    def __init__(self, client: MovideskClient) -> None:
        self.client = client
        self._services: dict[int, Service] | None = None
        self._agents_by_email: dict[str, Agent] = {}
        self._agents_by_id: dict[str, Agent] = {}

    # --- serviços ---------------------------------------------------------------

    async def services(self) -> dict[int, Service]:
        if self._services is None:
            raw = await self.client.list_services()
            services: dict[int, Service] = {}
            for s in raw:
                if s.get("isActive") is False:
                    continue
                parent = s.get("parentServiceId")
                services[int(s["id"])] = Service(
                    id=int(s["id"]), name=str(s.get("name", "")).strip(),
                    parent_id=int(parent) if parent else None,
                    # allowSelection: 1 agente, 2 cliente, 3 ambos. Sem o campo, assume selecionável.
                    selectable=s.get("allowSelection") in (None, 1, 3),
                )
            root = self.client.settings.service_root
            for svc in services.values():
                names, cur = [], svc
                while cur is not None:
                    names.append(cur.name)
                    cur = services.get(cur.parent_id) if cur.parent_id else None
                names.reverse()
                if names and names[0] == root:
                    names = names[1:]
                svc.path = SEP.join(names)
                if svc.parent_id in services:
                    services[svc.parent_id].children.append(svc.id)
            self._services = {k: v for k, v in services.items() if v.path}
        return self._services

    async def resolve_service(self, path: str, *, must_be_selectable: bool) -> Service:
        services = await self.services()
        wanted = normalize_path(path).casefold()
        for svc in services.values():
            if svc.path.casefold() == wanted:
                if must_be_selectable and not svc.selectable:
                    raise invalid_input(
                        f"O serviço `{svc.path}` existe, mas não pode ser escolhido num chamado (é um agrupador).",
                        "Use uma folha abaixo dele.",
                        f'service_path: "{self._first_selectable_child(svc, services)}"')
                return svc
        suggestions = difflib.get_close_matches(normalize_path(path), [s.path for s in services.values()], n=3, cutoff=0.4)
        hint = "Caminhos parecidos: " + "; ".join(f"`{s}`" for s in suggestions) if suggestions else \
            "Cite o caminho completo a partir do 1º nível, com ` > ` entre os níveis."
        raise invalid_input(f"O serviço `{path}` não existe no catálogo do Movidesk.", hint,
                            'service_path: "1 - Sistemas > Protheus - Módulos > FATURAMENTO"')

    @staticmethod
    def _first_selectable_child(svc: Service, services: dict[int, Service]) -> str:
        stack = list(svc.children)
        while stack:
            child = services[stack.pop(0)]
            if child.selectable:
                return child.path
            stack.extend(child.children)
        return svc.path

    async def subtree_ids(self, svc: Service) -> list[int]:
        services = await self.services()
        ids, stack = [], [svc.id]
        while stack:
            cur = stack.pop()
            ids.append(cur)
            stack.extend(services[cur].children)
        return sorted(ids)

    # --- agentes ----------------------------------------------------------------

    async def resolve_agent(self, owner: str) -> Agent:
        email = owner.strip().lower()
        if email == "me":
            email = self.client.settings.agent_email
            if not email:
                raise agent_email_missing()
        if "@" not in email:
            raise invalid_input(f"`{owner}` não é `me` nem um e-mail.", "Identifique o agente pelo e-mail.",
                                'owner: "fulano@rozac.com.br"')
        if email not in self._agents_by_email:
            person = await self.client.find_person_by_email(email)
            if person is None:
                raise invalid_input(f"Nenhuma pessoa com o e-mail `{email}` no Movidesk.",
                                    "Confira o e-mail; se for o seu, corrija em /plugin → movidesk.")
            agent = Agent(id=str(person["id"]), name=person.get("businessName", email), teams=_team_names(person.get("teams")))
            self._agents_by_email[email] = agent
            self._agents_by_id[agent.id] = agent
        return self._agents_by_email[email]

    async def agent_by_id(self, person_id: str) -> Agent | None:
        if person_id not in self._agents_by_id:
            person = await self.client.get_person(person_id)
            if person is None:
                return None
            self._agents_by_id[person_id] = Agent(id=person_id, name=person.get("businessName", ""),
                                                  teams=_team_names(person.get("teams")))
        return self._agents_by_id[person_id]
