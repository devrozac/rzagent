# DESIGN — plugin `movidesk`

> Fase 0 do `TEMPLATE-plano-artefatos-agentes.md`. Status: **aprovado em 2026-11-30 (Checkpoint 0)**.

## 1. Briefing

| Campo | Valor | Origem |
|---|---|---|
| Nome | plugin `movidesk`, marketplace `rzagent` (D1) | pedido |
| Domínio | Service desk interno da TI da ROZAC no Movidesk | `devrzc-movidesk` v0.1.0 |
| Objetivo | O dev consulta, tria e atualiza chamados do Movidesk sem sair do Claude Code, e transforma chamados em trabalho de desenvolvimento | pedido + v0.1.0 |
| Problemas que resolve | (1) Hoje o dev precisa colar o texto do chamado na conversa, porque nada acessa o Movidesk. (2) Triar exige lembrar o catálogo (Serviço, Categoria, Urgência, Responsável). (3) Converter chamado em tarefa de dev (repro, esperado, sistema afetado) é feito à mão. (4) Atualizar status e registrar ação exige sair para a interface web. | inferido; **validar na baseline** |
| Quem usa e onde | Devs da TI da ROZAC, no Claude Code | resposta da Fase 0 |
| Sistemas externos | API REST do Movidesk (`https://api.movidesk.com/public/v1`) | v0.1.0 / plano Fase 3 |
| Fora do escopo | Uso por agentes de suporte ou no claude.ai; automação sem humano; SLA (não está em uso); anexos; exclusão de tickets; outras APIs do Movidesk (atividades, relatórios; Serviços e Pessoas só com leitura interna do servidor, decisão C1 do [TOOLS.md](mcp/movidesk-server/TOOLS.md)) | inferido; validar |
| Destino | Novo marketplace neste repo (`rzagent`); o `devrzc-plugins` será aposentado | resposta da Fase 0 |
| Idioma do conteúdo | pt-BR; identificadores em inglês | v0.1.0 (ADR 0001) |
| Stack para código | Python ≥ 3.10, SDK oficial `mcp`, gerenciado com `uv` | resposta da Fase 0 |
| Modelos-alvo | `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5` | padrão; validar |
| Licença | `UNLICENSED` (uso interno) | v0.1.0 |

## 2. Versões das especificações (conferidas em 2026-11-30)

| Fonte | Versão usada | Impacto no desenho |
|---|---|---|
| Agent Skills spec (agentskills.io/specification) | atual: `name`, `description` obrigatórios; `license`, `compatibility`, `metadata`, `allowed-tools` (experimental) | `metadata.version` nas skills |
| Skill authoring best practices (Anthropic) | atual | descriptions em 3ª pessoa, corpo ≤500 linhas |
| Claude Code | v2.1.331 instalado | skills com `disable-model-invocation`, `context: fork`, `agent`, `allowed-tools`, `argument-hint`, `${CLAUDE_SKILL_DIR}`; `plugin.json` com `userConfig` (`sensitive`), `network.hosts` (≥2.1.328); `claude plugin eval` (≥2.1.269) com **mocks de MCP** em `evals/mocks/<server>/<tool>.md` |
| MCP spec | **2026-07-28** | stateless: sem `initialize`, `server/discover` obrigatório, `resultType` em todo resultado, `tools/list` determinístico, MRTR no lugar de elicitation iniciada pelo servidor, Logging deprecado (log no stderr) |
| SDK Python `mcp` | **2.3.0** (Python ≥3.10) | alvo da implementação; confirmar na Fase 4 que já fala a revisão 2026-07-28 |
| Writing effective tools for agents | atual | poucas tools por fluxo, `response_format`, erros acionáveis |
| API Movidesk Tickets | [Tickets](https://atendimento.movidesk.com/kb/pt-br/article/256/movidesk-ticket-api), [Tickets/Past](https://atendimento.movidesk.com/kb/pt-br/article/446011/movidesk-ticket-api-past) | ver fatos abaixo |

Fatos da API que guiam o desenho:
- Token na query string (`?token=`): URL nunca vai para log nem para mensagem de erro.
- `/tickets` só traz `lastUpdate` ≤ 90 dias; os mais antigos estão em `/tickets/past`.
- Listagem exige `$select`; OData `$filter`, `$orderby`, `$top` (≤100), `$skip`, `$expand`. Ações não vêm na listagem.
- 10 req/min (7h01–18h59); 3 falhas seguidas geram 429 com bloqueio de 60 s. Por isso, sem retry automático.
- `POST /tickets` cria; `PATCH /tickets?id=` é parcial. `actions` sem `id` é **inserida**. Outros arrays podem ser **substituídos**, então as tools de escrita só enviam campos escalares de uma lista permitida.
- Ação `type=1` interna, `type=2` pública (a pública notifica o solicitante).

## 3. Arquitetura de artefatos

Regra da seção 3 do template: o MCP dá a capacidade, a skill ensina a usar bem e os workflows empacotam os processos que o dev dispara.

### 3.1 MCP server `movidesk` — MVP

| Item | Decisão |
|---|---|
| Transporte | stdio (uso local no Claude Code) |
| Execução | `uv run --project ${CLAUDE_PLUGIN_ROOT}/mcp/movidesk-server movidesk-server`, com `UV_PROJECT_ENVIRONMENT=${CLAUDE_PLUGIN_DATA}/venv` para o venv não ficar na pasta do plugin, que muda a cada versão |
| Autenticação | `userConfig.api_token` (`sensitive: true`, cofre do SO) → `env.MOVIDESK_API_TOKEN`. Sem token, o servidor sobe e as tools explicam como configurar |
| Rede | `network.hosts: ["api.movidesk.com"]` |
| Annotations | leitura: `readOnlyHint`; escrita: `destructiveHint`/`openWorldHint` conforme a tabela |

Tools previstas (o contrato final sai na Fase 4a, desenhado a partir das tarefas da baseline):

| Tool | Fluxo atendido | Tipo |
|---|---|---|
| `movidesk_ticket_get` | Ler um chamado por número ou protocolo, com ações em texto puro; procura em `/tickets` e depois em `/tickets/past`; `response_format: concise\|detailed` | leitura |
| `movidesk_ticket_search` | Achar chamados por filtros tipados (status, justificativa, responsável, equipe, serviço, categoria, urgência, solicitante, períodos), com paginação e truncamento orientado. O modelo nunca manda `$filter` cru | leitura |
| `movidesk_ticket_update` | Triar ou mover um chamado: status + justificativa, serviço, categoria, urgência, responsável/equipe. Só campos escalares permitidos. `dry_run` padrão `true` devolve o diff; aplicar exige `dry_run: false` | escrita (não destrutiva, idempotente) |
| `movidesk_ticket_add_action` | Registrar ação interna ou pública. `dry_run` padrão `true`; ação pública marcada como de mundo aberto (notifica o solicitante) | escrita (não idempotente) |
| `movidesk_ticket_create` | Abrir chamado (ex.: tarefa interna da TI) | escrita — **condicional à baseline** (D5) |

Confirmação de escrita em duas camadas: (1) `dry_run` padrão no servidor, que mostra o que vai mudar; (2) as tools de escrita **não** entram no `allowed-tools` de nenhuma skill, então o Claude Code sempre pede permissão.

Resources/prompts: avaliar na Fase 4a se o catálogo de serviços (lista de status, serviços, equipes) vale como resource. Hoje ele vive na skill.

### 3.2 Skill de conhecimento — MVP condicional (D2)

| Nome | Cobre | Fronteira |
|---|---|---|
| `handling-movidesk-tickets` | Como traduzir pedidos em chamadas das tools (`movidesk:movidesk_ticket_search` etc.); semântica dos status e justificativas da ROZAC; catálogo de serviços e regra equipe-segue-serviço; regras de redação de ação interna × pública; quando usar `dry_run` | Não descreve passos de workflow (isso fica nos `/comandos`). Conteúdo inicial vem da `support-process` v0.1.0, **cortado ao que a baseline mostrar que o modelo erra** |

Você não marcou "conhecimento do processo" no MVP. Mesmo assim, a triagem e as buscas dependem de saber o catálogo e o significado dos status da ROZAC, que o modelo não tem como saber. Proposta: medir na baseline e incluir só se houver lacuna.

### 3.3 Skills de workflow — MVP

| Nome | Entrega | Onde roda |
|---|---|---|
| `/movidesk:triage-ticket <id>` | Lê o chamado, propõe Serviço/Categoria/Urgência/Responsável com justificativa, mostra o diff (`dry_run`) e aplica após o ok | contexto principal (interativo, pede confirmação) |
| `/movidesk:ticket-to-dev <id>` | Converte o chamado numa especificação de trabalho de dev (contexto, repro, esperado × atual, sistema afetado, critérios de aceite, dúvidas para o solicitante) a partir do template em `assets/`. Opcional: registra ação interna com o resumo | contexto principal; busca no código do repo, se pedida, via `Explore` |

Backlog (só entra com lacuna na baseline): `/movidesk:reply-ticket <id>` (redigir e postar ação pública), `/movidesk:report-backlog [área]` (resumo do BACKLOG por área).

### 3.4 Subagentes

MVP: nenhum. Os dois workflows são interativos e curtos. Backlog: `backlog-analyst` (só leitura: `movidesk_ticket_search`/`get`), se `report-backlog` entrar, porque varrer dezenas de tickets é verboso e deve devolver só o resumo.

### 3.5 Hooks

MVP: nenhum. A garantia de escrita já vem do `dry_run` mais o prompt de permissão. Backlog: `PreToolUse` em `movidesk_ticket_add_action` bloqueando texto com padrão de segredo (token, senha), se a baseline mostrar o risco.

### 3.6 MVP × backlog

| MVP | Condicional à baseline | Backlog |
|---|---|---|
| MCP: `ticket_get`, `ticket_search`, `ticket_update`, `ticket_add_action` · workflows `triage-ticket`, `ticket-to-dev` | skill `handling-movidesk-tickets` · tool `ticket_create` | `reply-ticket`, `report-backlog`, subagente `backlog-analyst`, hook anti-segredo, resources de catálogo |

## 4. Árvore de pastas proposta

```
rzagent/
├── .claude-plugin/
│   └── marketplace.json                 # catálogo do marketplace (D1)
├── plugins/
│   └── movidesk/
│       ├── .claude-plugin/plugin.json   # 0.1.0, userConfig.api_token, network.hosts
│       ├── .mcp.json                    # servidor movidesk via uv, sem segredos
│       ├── skills/
│       │   ├── handling-movidesk-tickets/   # condicional
│       │   │   ├── SKILL.md
│       │   │   └── references/          # status.md, service-catalog.md, writing-actions.md
│       │   ├── triage-ticket/
│       │   │   ├── SKILL.md
│       │   │   └── assets/triage-proposal.md
│       │   └── ticket-to-dev/
│       │       ├── SKILL.md
│       │       └── assets/dev-spec.md
│       ├── mcp/
│       │   └── movidesk-server/
│       │       ├── pyproject.toml, uv.lock
│       │       ├── src/movidesk_server/  # server.py, tools/, clients/movidesk.py, odata.py, format.py, config.py
│       │       ├── test/                 # pytest com HTTP mockado
│       │       ├── evals/                # tarefas multi-passo verificáveis
│       │       ├── TOOLS.md              # contrato (Fase 4a)
│       │       ├── README.md
│       │       └── CHANGELOG.md
│       ├── evals/
│       │   ├── baseline/                 # runner e cenários da Fase 1
│       │   ├── quality/, trigger/        # casos do claude plugin eval (Fase 8)
│       │   └── BASELINE.md, PHASE8.md, PHASE9.md, PHASE10.md, SKILL-handling-movidesk-tickets.md
│       ├── DESIGN.md
│       ├── GLOSSARIO.md
│       ├── README.md
│       └── CHANGELOG.md
├── TEMPLATE-plano-artefatos-agentes.md
└── README.md
```

## 5. Decisões (aprovadas no Checkpoint 0, 2026-11-30)

| # | Decisão | Por quê |
|---|---|---|
| D1 | Marketplace `rzagent`, plugin `movidesk`, sem prefixo `devrzc-` | Slug simples pedido pelo template; o repo novo não herda o ADR do `devrzc-plugins`. Quem tem `devrzc-movidesk` instalado reinstala. A sigla passou de `rzc` para `rz` em 2026-11-30 (antes `rzcagent`) |
| D2 | Skill `handling-movidesk-tickets` entra se a baseline mostrar lacuna | A triagem depende do catálogo da ROZAC, que o modelo não conhece |
| D3 | Token pessoal de cada dev | As ações escritas aparecem em nome do dono do token; token de serviço perde a autoria |
| D4 | `uv` é pré-requisito na máquina do dev | Resolve Python e dependências sozinho. Bundle `.mcpb` fica no backlog |
| D5 | `movidesk_ticket_create` só entra com lacuna na baseline | Os devs recebem chamados mais do que abrem |
| D6 | `Resolvido` e `Cancelado` permitidos, sempre com `dry_run` + permissão | `Resolvido` dispara e-mail e fecha em 24 h; vale a confirmação dupla |
| D7 | Baseline e evals de MCP com mocks; leitura real quando houver token | Ainda não há token (pedido ao gestor). Evita alterar chamados reais |
| D8 | (Checkpoint 9, 2026-12-02) A skill de conhecimento é a fonte única do catálogo, dos status e das regras de ação. Os workflows leem as referências dela por `${CLAUDE_PLUGIN_ROOT}/skills/handling-movidesk-tickets/references/…` e pré-aprovam essa leitura com `Read(${CLAUDE_PLUGIN_ROOT}/skills/**)` no `allowed-tools`. Exceção: a regra do token fica também nos workflows | Evita que critério e checklist divirjam entre skill e workflow. A dependência vai num sentido só, e a skill de conhecimento continua autocontida. A regra do token é de segurança e precisa estar onde o workflow roda mesmo sem a skill carregada. `allowed-tools` não entra na skill de conhecimento: nela, o próprio carregamento pelo modelo passa a pedir permissão |
