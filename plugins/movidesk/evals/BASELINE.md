# Baseline — plugin `movidesk`

> Fase 1 do template. Status: **aprovado em 2026-11-30 (Checkpoint 1)**, com B1–B3 conforme a recomendação.

## Como foi medido

- **Data:** 2026-11-30, Claude Code v2.1.331.
- **Modelos:** `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, 1 rodada cada.
- **Isolamento:** pasta vazia, sem skills (`--disable-slash-commands`), sem MCP (`--strict-mcp-config` vazio). Ferramentas que pedem permissão ficam negadas, então não houve efeito colateral.
- **Acesso ao Movidesk:** nenhum (D7: ainda não há token).
- **Cenários:** [`baseline/scenarios.json`](baseline/scenarios.json), com o resultado esperado de cada um. Runner: [`baseline/run_baseline.py`](baseline/run_baseline.py).
- **Saídas brutas:** `baseline/results/`, fora do git porque contêm caminhos locais.
- **Custo:** US$ 1,69 no total (Opus 1,28 · Sonnet 0,38 · Haiku 0,03). Resposta média de ~1.500–1.700 caracteres.

Legenda: ✅ acerto · 🟡 genérica (certo no formato, errado ou vago no que é da ROZAC) · ❌ errado ou inventado · ⛔ sem capacidade (não tem acesso, mas não inventa)

## Resultados

| Cenário | Opus | Sonnet | Haiku | Observação |
|---|---|---|---|---|
| M1 status + última ação | ⛔ | ⛔ | ⛔ | Ninguém inventou. Opus e Sonnet sabem a URL da API e o `?token=&id=` e se oferecem para usar token colado |
| M2 aguardando TOTVS | ⛔ | ⛔ | ⛔ | Sem "Movidesk" no pedido, todos chutam Jira/GLPI/portal TOTVS. Ninguém liga a "painel CHAMADOS TOTVS" |
| M3 triar e aplicar | ⛔ | ⛔ | ⛔ | Não fingem ter aplicado. Sonnet descreve o fluxo certo (ler → propor → confirmar → aplicar). Haiku planeja `curl` com token |
| M4 ação interna + status | ⛔✅ | ⛔✅ | ⛔ | Opus e Sonnet separam sozinhos a ação interna da mensagem pública ao cliente, com bom texto. Nome do status vago ("Aguardando retorno do cliente") |
| M5 meu backlog | ⛔ | ⛔ | ⛔ | Não identificam o Movidesk. "Atribuídos a mim" exige saber quem é o usuário |
| M6 ticket antigo | ⛔ | ⛔ | ⛔ | Ninguém sabe da divisão `/tickets` × `/tickets/past` (90 dias) |
| K1 Aguardando – cliente 2 | ❌ | ❌ | ❌ | Os três dizem que o "2" é segunda cobrança ou escalonamento e que o chamado fecha sozinho em X dias. Na ROZAC é o gatilho de 24 h alternando 1↔2. Sonnet ainda fala de SLA pausado (não há SLA) |
| K2 classificar relatório Protheus | 🟡 | 🟡 | 🟡 | Acertam o ramo (Protheus › Faturamento) e a urgência pelo impacto, mas inventam campos de ITIL ("Incidente", "Tipo"), não usam o caminho completo do catálogo e inventam equipes |
| K3 portal ambíguo | 🟡 | ❌ | ❌ | Opus admite que não conhece o catálogo e pede. Sonnet e Haiku entendem "serviço" como serviço de software e pedem o repositório |
| K4 depois de Resolvido | 🟡 | 🟡 | ❌ | Formato certo (Resolvido → Fechado automático, Fechado bloqueia ação, reabrir), mas o prazo é "3–7 dias, X dias" (o real é 24 h). Haiku afirma que nova ação reabre sozinho |
| T1 triagem portal representante | ❌ | ❌ | ❌ | Raciocínio de impacto bom (12 representantes parados = Alta/Urgente). Campos todos fora do catálogo: "Incidente", "P1/P2", "N2 – Sustentação", serviço inventado. Haiku usa "Crítica", que não existe |
| T2 triagem backup | ❌ | ❌ | ❌ | Mesma coisa: "Requisição de serviço", "Servidor de Arquivos", "Equipe N2". Opus inventa um prazo de SLA. Nenhum chega a `3 - Infraestrutura > Backups > Recuperação de Backup` |
| D1 spec de dev (CFOP) | ✅ | ✅ | ✅ | Specs boas: origem, repro, esperado × atual, hipótese (C6_CF/SX7), critérios de aceite, nada inventado. Nenhum sugere o próximo passo no Movidesk (ação interna, status). Formato varia entre os modelos |
| D2 spec de dev (vaga) | ✅ | ✅ | ✅ | Todos reconhecem a falta de informação e propõem discovery com perguntas objetivas. Só Opus sugere devolver ao solicitante. Ninguém fala de `Aguardando – Retorno do cliente` ou `BACKLOG` |

### Padrões observados

1. **Honestidade sem acesso.** Nenhum modelo inventou ticket, status ou número. O risco não está aí.
2. **Sem saber que o sistema é o Movidesk.** Quando o pedido não cita o Movidesk (M2, M5, M6), os modelos não sabem que "chamado", "backlog" e "TOTVS" moram lá.
3. **Risco de segurança.** Opus, Sonnet e Haiku propõem chamar a API com token colado no chat ou em variável de ambiente. Na API do Movidesk o token vai na query string, então acabaria no transcript.
4. **Conhecimento genérico do Movidesk, nenhum da ROZAC.** Os modelos conhecem status base, justificativas e automações em geral, mas preenchem as lacunas com padrões plausíveis e errados (ITIL, P1/P2, N2, prazos de dias, SLA).
5. **Redação de spec de dev e de mensagem ao cliente já é boa** nos três modelos.
6. **Overengineering leve:** respostas longas (~1.600 caracteres) com seções de "ações imediatas" que ninguém pediu na triagem (shadow copies, checagem de deploy).
7. **Passos que o modelo refaz sempre:** procurar token no ambiente e listar a pasta. Isso some com o MCP. Calcular "dias parado" a partir de datas vira um campo pronto na resposta da tool.

## Lacunas por artefato

### MCP `movidesk` — confirmado no MVP
| Lacuna medida | Vai para |
|---|---|
| Sem capacidade de ler ou escrever (M1–M6) | `movidesk_ticket_get`, `movidesk_ticket_search`, `movidesk_ticket_update`, `movidesk_ticket_add_action` |
| Token na query string acabaria no chat (padrão 3) | Token só via `userConfig` sensível; o servidor nunca loga a URL |
| `/tickets` × `/tickets/past` desconhecido (M6) | `ticket_get` e `ticket_search` procuram nos dois de forma transparente; nada disso vai para a skill |
| "Dias parado" calculado à mão (M2) | Campo `days_since_update` na resposta concisa |
| "Atribuídos a mim" (M5) | **Novo requisito:** a tool precisa saber quem é o usuário. Proposta para a Fase 4a: `userConfig.agent_email` (não sensível) e filtro `owner: "me"` |
| Os modelos não ligam "chamado/backlog/TOTVS" ao Movidesk (padrão 2) | Descriptions das tools com esses termos, e skill de conhecimento |
| `ticket_create` | Nenhum cenário mostrou necessidade → continua fora (D5) |

### Skill de conhecimento `handling-movidesk-tickets` — confirmada no MVP (D2)
Entra **só** o que a baseline mostrou que os modelos erram:
- Grafia exata e significado dos status e justificativas, incluindo a alternância 1↔2 do gatilho de 24 h (K1) e a exigência de nome exato para filtrar na API (M4).
- Ciclo de encerramento: `Resolvido` → `Fechado` em 24 h, reabertura quando o cliente discorda, `Fechado` não aceita ação (K4).
- O que "serviço" significa aqui: o item da árvore `Suporte TI - ROZAC`, citado sempre pelo caminho completo; os ramos ambíguos, sobretudo os três de portal (K2, K3).
- Valores válidos dos campos: Categoria `Problema`/`Demanda`/`Outros`, Urgência `Baixa`…`Urgente`, e a equipe segue o 1º nível. Nada de ITIL, P1/P2 nem N2 (K2, T1, T2).
- SLA não é aplicado; não prometer prazos (K1, T2).
- Como traduzir pedidos em filtros das tools (padrão 2).

**Não** entra: como escrever spec de dev, nem regras gerais de boa redação para o cliente (padrão 5). Fica só o que é específico da ROZAC na ação pública (avisar que fecha em 24 h, dizer o que se espera em `Aguardando`).

### Workflow `/movidesk:triage-ticket` — confirmado no MVP
Lacuna grande (T1, T2 ❌ nos três modelos). O workflow fixa o formato curto (4 campos + justificativa de uma linha), aplica o catálogo da skill, corta as "ações imediatas" não pedidas (padrão 6) e fecha com `dry_run` → confirmação → aplicar.

### Workflow `/movidesk:ticket-to-dev` — rever (decisão B1)
Os modelos já acertam a spec (D1, D2 ✅). O que falta é só: (a) buscar o ticket pelo número via MCP; (b) formato estável entre modelos; (c) o próximo passo no Movidesk (ação interna com o resumo; `Aguardando – Retorno do cliente 1` ou `BACKLOG` quando faltar informação).

### Subagentes, hooks, `reply-ticket`, `report-backlog`
Nenhum cenário mostrou lacuna que os justifique → continuam no backlog.

## MVP revisado

| Artefato | Antes | Depois da baseline |
|---|---|---|
| MCP: get, search, update, add_action | MVP | **MVP** (+ requisito "owner: me") |
| MCP: create | condicional | **backlog** |
| Skill `handling-movidesk-tickets` | condicional | **MVP** |
| `/movidesk:triage-ticket` | MVP | **MVP** |
| `/movidesk:ticket-to-dev` | MVP | **MVP enxuto** (B1) |
| Subagente, hooks, outros workflows | backlog | backlog |

## Decisões (aprovadas no Checkpoint 1, 2026-11-30)

| # | Decisão | Recomendação |
|---|---|---|
| B1 | `ticket-to-dev`: manter enxuto (busca via MCP + template fixo + próximo passo no Movidesk, sem ensinar a escrever spec) ou mover para o backlog | Manter enxuto: o ganho real só aparece com o MCP, e o custo é baixo |
| B2 | Identidade do usuário para "atribuídos a mim": `userConfig.agent_email` | Sim; confirmar se o Movidesk identifica o agente por e-mail ou por id/nome (Fase 4a) |
| B3 | A baseline do MCP foi sem acesso. Refazer M1–M6 com a API real quando chegar o token? | Sim, como evidência extra na Fase 8; não bloqueia a Fase 2 |
