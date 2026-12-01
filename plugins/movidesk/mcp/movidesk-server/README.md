# MCP server `movidesk`

Servidor MCP (stdio) que dá ao Claude Code acesso aos chamados do Movidesk da TI da ROZAC: ler, buscar, triar e registrar ações. Fala a revisão **2026-07-28** da spec MCP, com o SDK Python oficial `mcp` 2.3.

O contrato de cada tool (parâmetros, respostas, erros, annotations) está em [TOOLS.md](TOOLS.md).

## Tools

| Tool | O que faz | Escreve? |
|---|---|---|
| `movidesk_ticket_get` | Lê um chamado pelo número ou protocolo, com as últimas ações | não |
| `movidesk_ticket_search` | Busca por status, justificativa, equipe, responsável (`me`), serviço, datas e assunto | não |
| `movidesk_ticket_update` | Muda status, serviço, categoria, urgência, equipe e agente | sim, com `dry_run` padrão |
| `movidesk_ticket_add_action` | Registra ação interna ou pública, com mudança de status opcional | sim, com `dry_run` padrão |

As escritas sempre passam por dois passos: o `dry_run` devolve o diff e um `expected_last_update`; aplicar exige esse valor. Se o chamado mudou entre os dois passos, a tool recusa (`CONFLICT`).

## Instalação

Pré-requisito: [`uv`](https://docs.astral.sh/uv/) (D4 do DESIGN). Com o plugin `movidesk` instalado, o Claude Code sobe o servidor pelo `.mcp.json` do plugin; não há passo manual.

Configure em `/plugin` → `movidesk`:

| Campo | Variável de ambiente | Uso |
|---|---|---|
| Token da API (sensível, fica no cofre do sistema) | `MOVIDESK_API_TOKEN` | todas as chamadas. Gere o seu no Movidesk: as ações saem no seu nome |
| Seu e-mail no Movidesk | `MOVIDESK_AGENT_EMAIL` | `owner: "me"` e autoria das ações |

Nunca cole o token no chat: na API do Movidesk ele vai na URL e ficaria no histórico da conversa.

Variáveis opcionais (testes ou mudança na API): `MOVIDESK_BASE_URL`, `MOVIDESK_RECENT_WINDOW_DAYS` (padrão 90), `MOVIDESK_SERVICE_ROOT` (padrão `Suporte TI - ROZAC`).

## Limites e comportamento

- **10 requisições por minuto** (limite da API). O servidor conta localmente e recusa antes de a API bloquear (`RATE_LIMITED`, com os segundos de espera). Não há retry automático, porque cada falha repetida aumenta o bloqueio da API.
- O catálogo de serviços (`/services`) e as pessoas (`/persons`) são lidos uma vez por sessão, em cache.
- Logs estruturados em stderr, só com metadados (rota, status HTTP, duração, código de erro). Nunca a URL, o token ou texto de chamado.

## Desenvolvimento

```bash
cd plugins/movidesk/mcp/movidesk-server
uv sync
uv run pytest                         # unitários, com HTTP mockado (respx)
uv run python scripts/smoke_stdio.py  # sobe via stdio e chama uma tool (sem token: TOKEN_MISSING)
```

**Integração com a API real** ([test/test_integration.py](test/test_integration.py)): confirma os pontos V1–V9 do TOOLS.md §10. É pulada sem token.

```bash
MOVIDESK_API_TOKEN=... MOVIDESK_AGENT_EMAIL=... uv run pytest test/test_integration.py -v
# escrita (V8, V9): também MOVIDESK_TEST_TICKET=<número de um chamado de teste>
```

**MCP Inspector:** `npx @modelcontextprotocol/inspector uv run --project . movidesk-server`, com as variáveis acima no ambiente.

## Estrutura

```
src/movidesk_server/
├── server.py          # registro das tools (descriptions, schemas, annotations)
├── tools/             # lógica: read.py (get, search), write.py (update, add_action), Runtime com cache
├── clients/movidesk.py# HTTP, limite de requisições, mapeamento de erros
├── directory.py       # caminho do serviço → id, e-mail → agente
├── odata.py           # $filter tipado, com aspas escapadas
├── format.py          # JSON da API → resposta concise/detailed
├── models.py          # outputSchema
├── errors.py          # erros acionáveis
└── config.py          # variáveis de ambiente
```
