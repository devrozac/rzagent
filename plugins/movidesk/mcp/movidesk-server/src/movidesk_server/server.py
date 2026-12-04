"""Ponto de entrada do servidor MCP `movidesk` (stdio).

Registra as quatro tools do contrato (TOOLS.md). Descriptions, parâmetros e annotations
seguem o contrato; a lógica fica em tools/, testável sem o protocolo.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Annotated, Literal, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field, ValidationError

from movidesk_server import __version__
from movidesk_server.clients.movidesk import log
from movidesk_server.config import Settings
from movidesk_server.errors import MovideskError, invalid_input
from movidesk_server.format import search_text, ticket_text, write_text
from movidesk_server.models import SearchOut, TicketOut, WriteOut
from movidesk_server.tools import Runtime, read, write

M = TypeVar("M", bound=BaseModel)

# Mensagens dos erros de validação do schema que o modelo mais comete, no formato do TOOLS.md §7.
_RULES = {
    "string_too_short": lambda c: f"precisa de pelo menos {c.get('min_length')} caracteres",
    "string_too_long": lambda c: f"aceita no máximo {c.get('max_length')} caracteres",
    "greater_than_equal": lambda c: f"precisa ser maior ou igual a {c.get('ge')}",
    "less_than_equal": lambda c: f"precisa ser menor ou igual a {c.get('le')}",
    "literal_error": lambda c: f"aceita só {c.get('expected')}",
    "missing": lambda c: "é obrigatório",
    "int_parsing": lambda c: "precisa ser um número inteiro",
    "int_type": lambda c: "precisa ser um número inteiro",
    "bool_parsing": lambda c: "precisa ser true ou false",
    "list_type": lambda c: 'precisa ser uma lista, ex.: ["valor"]',
    "string_type": lambda c: "precisa ser texto",
}


def schema_error(tool: str, exc: ValidationError) -> MovideskError:
    """Traduz o ValidationError do SDK (inglês, com links do pydantic) num INVALID_INPUT acionável.
    Só cita os nomes dos campos e as regras, não os valores, que são dados do chamado."""
    problems = []
    for err in exc.errors():
        name = ".".join(str(p) for p in err["loc"]) or "argumentos"
        rule = _RULES.get(err["type"])
        problems.append(f"`{name}` {rule(err.get('ctx') or {}) if rule else 'tem valor inválido (' + err['msg'] + ')'}")
    return invalid_input(f"Parâmetros inválidos em {tool}: " + "; ".join(problems) + ".",
                         "Corrija só esses parâmetros e chame de novo; o resto pode ficar igual.")


class MovideskServer(MCPServer):
    async def call_tool(self, name, arguments, context=None):  # type: ignore[override]
        try:
            return await super().call_tool(name, arguments, context)
        except ToolError as exc:
            if not isinstance(exc.__cause__, ValidationError):
                raise
            err = schema_error(name, exc.__cause__)
            log("tool_error", tool=name, code=err.code)
            return CallToolResult(is_error=True, content=[TextContent(type="text", text=err.render())],
                                  structured_content={"code": err.code, "message": err.render()})


server = MovideskServer(
    name="movidesk",
    version=__version__,
    instructions=(
        "Chamados do Movidesk da TI da ROZAC. Leitura: movidesk_ticket_get e movidesk_ticket_search. "
        "Escrita (movidesk_ticket_update, movidesk_ticket_add_action): sempre dry_run primeiro, mostre o diff ao dev "
        "e só aplique com o ok dele."
    ),
)
_runtime: Runtime | None = None


def runtime() -> Runtime:
    global _runtime
    if _runtime is None:
        _runtime = Runtime(Settings.from_env())
    return _runtime


async def _run(tool: str, call: Callable[[], Awaitable[M]], render: Callable[[M], str]) -> CallToolResult:
    try:
        out = await call()
    except MovideskError as exc:
        log("tool_error", tool=tool, code=exc.code)
        return CallToolResult(is_error=True, content=[TextContent(type="text", text=exc.render())],
                              structured_content={"code": exc.code, "message": exc.render()})
    log("tool_ok", tool=tool)
    return CallToolResult(content=[TextContent(type="text", text=render(out))],
                          structured_content=out.model_dump(mode="json"))


Format = Annotated[Literal["concise", "detailed"], Field(description="concise (padrão) para responder; detailed para o histórico completo.")]
Names = Annotated[list[str] | None, Field(description="Grafia exata da tela; vários valores combinam com OU.")]


@server.tool(
    name="movidesk_ticket_get",
    description=(
        "Lê um chamado do Movidesk da TI da ROZAC pelo número (ou protocolo): status, justificativa, serviço, responsável, "
        "solicitante, datas, dias sem atualização e as últimas ações. Encontra também chamados antigos, sem configuração extra. "
        "Use para \"status do chamado 4821\", \"o que foi feito no chamado\", antes de triar ou de registrar uma ação. "
        "Para achar chamados sem saber o número, use movidesk_ticket_search."
    ),
    annotations=ToolAnnotations(title="Ler chamado", read_only_hint=True, open_world_hint=False),
)
async def movidesk_ticket_get(
    ticket_number: Annotated[int | None, Field(ge=1, description="Número do chamado. Informe este ou protocol.")] = None,
    protocol: Annotated[str | None, Field(description="Protocolo do chamado. Informe este ou ticket_number.")] = None,
    actions_limit: Annotated[int, Field(ge=0, le=50, description="Últimas N ações (concise).")] = 3,
    response_format: Format = "concise",
) -> Annotated[CallToolResult, TicketOut]:
    return await _run("movidesk_ticket_get",
                      lambda: read.ticket_get(runtime(), ticket_number, protocol, actions_limit, response_format), ticket_text)


@server.tool(
    name="movidesk_ticket_search",
    description=(
        "Busca chamados do Movidesk da TI da ROZAC por filtros: status, justificativa, equipe, responsável (`me` para "
        "\"meus chamados\"), serviço pelo caminho completo, categoria, urgência, solicitante, texto do assunto e datas. Use para "
        "backlog, chamados parados esperando a TOTVS ou o solicitante, \"atribuídos a mim\", painéis e chamados antigos. "
        "Valores de status, justificativa e equipe com a grafia exata da tela. Devolve a contagem e uma página de resultados; "
        "para ler o histórico de um chamado, use movidesk_ticket_get."
    ),
    annotations=ToolAnnotations(title="Buscar chamados", read_only_hint=True, open_world_hint=False),
)
async def movidesk_ticket_search(
    status: Names = None,
    justification: Annotated[list[str] | None, Field(description="Grafia exata, ex.: as duas \"Aguardando – Retorno do cliente 1\" e \"… 2\".")] = None,
    team: Annotated[list[str] | None, Field(description="Equipe exata, ex.: \"1 - Sistemas / ERP\".")] = None,
    owner: Annotated[str | None, Field(description="`me`, e-mail de um agente, ou `none` (sem agente).")] = None,
    service_path: Annotated[str | None, Field(description="Caminho completo de um ramo ou folha; inclui tudo abaixo dele. Ex.: \"1 - Sistemas > Protheus - Módulos\".")] = None,
    category: Annotated[list[str] | None, Field(description="Problema, Demanda, Outros.")] = None,
    urgency: Annotated[list[str] | None, Field(description="Baixa, Média, Alta, Urgente.")] = None,
    requester_email: Annotated[str | None, Field(description="E-mail do solicitante.")] = None,
    subject_contains: Annotated[str | None, Field(min_length=3, max_length=100, description="Trecho do assunto, sem diferenciar maiúsculas.")] = None,
    created_after: Annotated[str | None, Field(description="Data ISO, ex.: 2026-06-01.")] = None,
    created_before: Annotated[str | None, Field(description="Data ISO.")] = None,
    updated_after: Annotated[str | None, Field(description="Data ISO.")] = None,
    updated_before: Annotated[str | None, Field(description="Data ISO.")] = None,
    include_history: Annotated[bool, Field(description="Inclui chamados sem atualização há mais de 90 dias, ao custo de uma requisição a mais. Deixe false para backlog, parados e meus chamados. Liga sozinho com filtro de data antigo; ligue à mão só para chamado antigo sem data.")] = False,
    order_by: Literal["last_update", "created_at"] = "last_update",
    order: Annotated[Literal["asc", "desc"], Field(description="asc para \"do mais antigo para o mais novo\".")] = "desc",
    limit: Annotated[int, Field(ge=1, le=50)] = 20,
    offset: Annotated[int, Field(ge=0)] = 0,
    response_format: Format = "concise",
) -> Annotated[CallToolResult, SearchOut]:
    return await _run("movidesk_ticket_search", lambda: read.ticket_search(
        runtime(), status=status, justification=justification, team=team, owner=owner, service_path=service_path,
        category=category, urgency=urgency, requester_email=requester_email, subject_contains=subject_contains,
        created_after=created_after, created_before=created_before, updated_after=updated_after,
        updated_before=updated_before, include_history=include_history, order_by=order_by, order=order,
        limit=limit, offset=offset, response_format=response_format), search_text)


DryRun = Annotated[bool, Field(description="true (padrão) devolve o diff sem aplicar. Aplique só depois do ok do dev.")]
Expected = Annotated[str | None, Field(description="Obrigatório com dry_run: false; vem da resposta do dry_run.")]
JUSTIFICATION_DOC = ("Só com status `Aguardando`, e só um nome da lista, ex.: `Aguardando – Retorno do cliente 1`. "
                     "`Cancelado` e `Resolvido` vão sem justificativa: o motivo vai no texto da ação.")


@server.tool(
    name="movidesk_ticket_update",
    description=(
        "Tria ou muda um chamado do Movidesk: status e justificativa, serviço (caminho completo), categoria, urgência, equipe e "
        "agente responsável. Por padrão roda em dry_run: devolve o diff sem aplicar. Mostre o diff ao dev e só depois chame de "
        "novo com dry_run: false e o expected_last_update recebido. `Resolvido` envia e-mail ao solicitante e fecha o chamado "
        "em 24 h. Para registrar uma ação junto com a mudança de status, use movidesk_ticket_add_action."
    ),
    annotations=ToolAnnotations(title="Triar ou mudar chamado", read_only_hint=False, destructive_hint=False,
                                idempotent_hint=True, open_world_hint=False),
)
async def movidesk_ticket_update(
    ticket_number: Annotated[int, Field(ge=1)],
    status: Annotated[str | None, Field(description="Grafia exata. Se o status exige justificativa, mande justification junto.")] = None,
    justification: Annotated[str | None, Field(description=JUSTIFICATION_DOC)] = None,
    service_path: Annotated[str | None, Field(description="Caminho completo de um item selecionável do catálogo.")] = None,
    category: str | None = None,
    urgency: str | None = None,
    team: Annotated[str | None, Field(description="Equipe exata.")] = None,
    owner: Annotated[str | None, Field(description="`me` ou e-mail do agente; precisa ser da equipe.")] = None,
    dry_run: DryRun = True,
    expected_last_update: Expected = None,
) -> Annotated[CallToolResult, WriteOut]:
    return await _run("movidesk_ticket_update", lambda: write.ticket_update(
        runtime(), ticket_number=ticket_number, status=status, justification=justification, service_path_=service_path,
        category=category, urgency=urgency, team=team, owner=owner, dry_run=dry_run,
        expected_last_update=expected_last_update), write_text)


@server.tool(
    name="movidesk_ticket_add_action",
    description=(
        "Registra uma ação num chamado do Movidesk: `internal` (análise técnica, o solicitante não vê) ou `public` (vai por "
        "e-mail ao solicitante). Aceita mudar status e justificativa na mesma operação, como \"pedir confirmação ao solicitante "
        "e passar para Aguardando – Retorno do cliente 1\". Por padrão roda em dry_run e devolve o texto final e o diff. Mostre "
        "ao dev e só aplique com dry_run: false e o expected_last_update. Uma análise interna e um pedido ao solicitante são "
        "duas ações, em duas chamadas."
    ),
    annotations=ToolAnnotations(title="Registrar ação no chamado", read_only_hint=False, destructive_hint=False,
                                idempotent_hint=False, open_world_hint=True),
)
async def movidesk_ticket_add_action(
    ticket_number: Annotated[int, Field(ge=1)],
    type: Annotated[Literal["internal", "public"], Field(description="internal: o solicitante não vê. public: vai por e-mail ao solicitante.")],
    text: Annotated[str, Field(min_length=1, max_length=10000, description="Texto puro; quebras de linha são preservadas.")],
    status: Annotated[str | None, Field(description="Opcional; grafia exata.")] = None,
    justification: Annotated[str | None, Field(description=JUSTIFICATION_DOC)] = None,
    dry_run: DryRun = True,
    expected_last_update: Expected = None,
) -> Annotated[CallToolResult, WriteOut]:
    return await _run("movidesk_ticket_add_action", lambda: write.ticket_add_action(
        runtime(), ticket_number=ticket_number, type=type, text=text, status=status, justification=justification,
        dry_run=dry_run, expected_last_update=expected_last_update), write_text)


def main() -> None:
    # stdout é reservado ao protocolo MCP; logs vão para stderr (clients/movidesk.py:log).
    server.run("stdio")
