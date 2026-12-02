# Contrato das tools — MCP server `movidesk`

> Fase 4a do template. Status: **aprovado em 2026-12-01 (Checkpoint 4a)**, com C1–C5 conforme a recomendação.
> Desenhado a partir das tarefas M1–M6 da [baseline](../../evals/BASELINE.md), não da lista de endpoints. Termos conforme o [GLOSSARIO](../../GLOSSARIO.md).

## Sumário

1. [Visão geral](#1-visão-geral)
2. [Convenções comuns](#2-convenções-comuns)
3. [`movidesk_ticket_get`](#3-movidesk_ticket_get)
4. [`movidesk_ticket_search`](#4-movidesk_ticket_search)
5. [`movidesk_ticket_update`](#5-movidesk_ticket_update)
6. [`movidesk_ticket_add_action`](#6-movidesk_ticket_add_action)
7. [Erros](#7-erros)
8. [Orçamento de requisições por tarefa da baseline](#8-orçamento-de-requisições-por-tarefa-da-baseline)
9. [Fora do contrato (resources, prompts, create)](#9-fora-do-contrato)
10. [A confirmar com o token real](#10-a-confirmar-com-o-token-real)
11. [Decisões](#11-decisões-aprovadas-no-checkpoint-4a-2026-12-01)

## 1. Visão geral

| Tool | Tarefa da baseline | Annotations | Requisições |
|---|---|---|---|
| `movidesk_ticket_get` | M1, M6 (2º passo), base das escritas | `readOnlyHint: true`, `openWorldHint: false` | 1 (2 se cair no `/tickets/past`) |
| `movidesk_ticket_search` | M2, M5, M6 | `readOnlyHint: true`, `openWorldHint: false` | 1 (2 com o histórico) |
| `movidesk_ticket_update` | M3, M4 (status) | `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false` | dry_run 1–3 · aplicar 3 |
| `movidesk_ticket_add_action` | M4 | `readOnlyHint: false`, `destructiveHint: false`, `idempotentHint: false`, `openWorldHint: true` | dry_run 1 · aplicar 3 |

Por que só quatro: cada tarefa medida cabe nelas, e cada tool a mais pesa no contexto de toda sessão. A `movidesk_ticket_create` continua fora (D5).

`openWorldHint: true` só na `add_action`, porque a ação pública vira e-mail para o solicitante, alguém fora da TI. As demais só mexem dentro do Movidesk.

## 2. Convenções comuns

**Identificação do chamado.** Sempre `ticket_number` (inteiro, o número que o dev vê). A `get` aceita também `protocol`. Um nome só por conceito evita o modelo mandar `id`, `ticket` ou `ticketId` a esmo.

**Nomes do Movidesk em grafia exata.** Status, justificativa, equipe, categoria e urgência vão e voltam com a grafia da tela (`Aguardando – Retorno do cliente 1`). O servidor não normaliza nem corrige: quem conhece os valores é a skill, e corrigir em silêncio esconderia um erro de grafia que quebraria o filtro em outro lugar. A exceção são categoria e urgência, listas fechadas e curtas da conta (`Problema`/`Demanda`/`Outros`; `Baixa`/`Média`/`Alta`/`Urgente`): o servidor recusa um valor fora delas com `INVALID_INPUT` e os valores válidos, já no `dry_run` e na busca. Sem isso, a escrita mostrava um diff que só a API recusava ao aplicar, e a busca devolvia zero chamados em silêncio (Fase 8, H4).

**Serviço pelo caminho completo.** Entrada e saída usam `service_path` no formato `1 - Sistemas > Protheus - Módulos > FATURAMENTO`, o mesmo que a skill usa. O servidor converte o caminho no id do serviço (ver §5), porque a API só aceita escrever o serviço por id.

**Responsável.** Na saída, `owner` vem como `Equipe » Agente` (ou `Equipe » —` sem agente). Na entrada, o agente é `me` ou um e-mail. `me` usa `MOVIDESK_AGENT_EMAIL`, vindo de `userConfig.agent_email`.

**Datas.** A API trabalha em UTC. A saída mostra o horário de `America/Sao_Paulo` (`2026-11-28 14:05`), porque é o que o dev vê na tela. A entrada aceita data (`2026-06-01`) ou data e hora ISO. `days_since_update` já vem calculado, porque a baseline mostrou o modelo calculando isso à mão (M2).

**`/tickets` × `/tickets/past`.** Transparente: o modelo nunca escolhe a rota. A `get` tenta `/tickets` e depois `/tickets/past`. A `search` explica a regra em §4.

**`response_format`.** `concise` (padrão) traz o necessário para responder e decidir o próximo passo; `detailed` traz o histórico completo. O padrão é o enxuto porque a maioria das perguntas (status, lista, "o que falta") se responde com ele.

**Formato do resultado.** Todo resultado traz `structuredContent` conforme o `outputSchema` da tool e um bloco de texto curto em Markdown com o mesmo conteúdo. O texto é o que o modelo lê com mais facilidade; o estruturado serve a clientes e evals.

**Limite de requisições.** A API permite 10 por minuto, e três falhas seguidas bloqueiam por 60 s, depois 120 s e 300 s. Por isso o servidor:
- mantém um contador local e, se uma chamada passaria do limite, recusa **antes** de chamar a API, dizendo quantos segundos esperar (`RATE_LIMITED`);
- não faz retry automático, porque cada falha repetida aumenta o bloqueio;
- guarda por 60 s, em memória, o último `GET` de cada chamado. O cache vale só para `dry_run` e leitura; a aplicação sempre relê o chamado antes do `PATCH` (ver "conflito" em §5) e de novo depois, para conferir que a escrita entrou.

**Escrita em dois passos.** `dry_run` é `true` por padrão e devolve o diff mais um `expected_last_update`. Para aplicar, o modelo repete a chamada com `dry_run: false` e o mesmo `expected_last_update`. Se o chamado mudou nesse meio-tempo, a tool recusa (`CONFLICT`), em vez de sobrescrever o trabalho de outra pessoa com base num diff velho.

**Só campos escalares.** O `PATCH` da API substitui listas inteiras (solicitantes, apontamentos). As tools de escrita só enviam campos escalares de uma lista permitida, mais a ação nova (sem `id`, que a API insere). Nenhuma lista existente é reenviada.

## 3. `movidesk_ticket_get`

**Description (para o modelo):**
> Lê um chamado do Movidesk da TI da ROZAC pelo número (ou protocolo): status, justificativa, serviço, responsável, solicitante, datas, dias sem atualização e as últimas ações. Encontra também chamados antigos, sem configuração extra. Use para "status do chamado 4821", "o que foi feito no chamado", antes de triar ou de registrar uma ação. Para achar chamados sem saber o número, use `movidesk_ticket_search`.

**Parâmetros**

| Nome | Tipo | Padrão | Regra |
|---|---|---|---|
| `ticket_number` | integer ≥ 1 | — | informe este **ou** `protocol` |
| `protocol` | string | — | informe este **ou** `ticket_number` |
| `actions_limit` | integer 0–50 | 3 | últimas N ações, da mais nova para a mais antiga. Ignorado em `detailed` |
| `response_format` | `concise` \| `detailed` | `concise` | |

**Resposta `concise`**

| Campo | Exemplo |
|---|---|
| `ticket_number`, `protocol` | `4821`, `null` |
| `subject` | `NF com CFOP errado para cliente de outro estado` |
| `status`, `justification`, `base_status` | `Aguardando`, `Aguardando – Retorno do cliente 1`, `Stopped` |
| `service_path` | `1 - Sistemas > Protheus - Módulos > FATURAMENTO` |
| `category`, `urgency` | `Problema`, `Alta` |
| `owner` | `1 - Sistemas / ERP » Fulano` |
| `requesters` | `["Maria Souza <maria@rozac.com.br>"]` |
| `created_at`, `last_update`, `days_since_update` | `2026-11-20 09:12`, `2026-11-28 14:05`, `3` |
| `is_closed` | `true` quando `Fechado`: não aceita ação nova |
| `actions[]` | `action_id`, `type` (`internal` \| `public`), `author`, `created_at`, `text` (texto puro, até 600 caracteres, com `…[truncado]`) |
| `actions_total` | `12`, para o modelo saber que há mais |

**Resposta `detailed`:** tudo acima, mais **todas** as ações com texto de até 4.000 caracteres cada, `created_by`, `resolved_at`, `closed_at` e e-mail e organização dos solicitantes. Se a soma passar de ~25.000 caracteres, as ações mais antigas viram uma linha (autor, data, tipo), e a resposta avisa como ler uma específica (`actions_limit` em `concise`, ou o painel web).

**Erros:** `NOT_FOUND` (procurou nas duas rotas), `INVALID_INPUT` (nenhum ou os dois identificadores), comuns de §7.

## 4. `movidesk_ticket_search`

**Description (para o modelo):**
> Busca chamados do Movidesk da TI da ROZAC por filtros: status, justificativa, equipe, responsável (`me` para "meus chamados"), serviço pelo caminho completo, categoria, urgência, solicitante, texto do assunto e datas. Use para backlog, chamados parados esperando a TOTVS ou o solicitante, "atribuídos a mim", painéis e chamados antigos. Valores de status, justificativa e equipe com a grafia exata da tela. Devolve a contagem e uma página de resultados; para ler o histórico de um chamado, use `movidesk_ticket_get`.

**Parâmetros** (todos opcionais, combinados com E; listas combinadas com OU)

| Nome | Tipo | Regra |
|---|---|---|
| `status` | string[] | grafia exata (`BACKLOG`, `Aguardando`) |
| `justification` | string[] | grafia exata; ex.: as duas de `Retorno do cliente` |
| `team` | string[] | equipe exata (`1 - Sistemas / ERP`) |
| `owner` | string | `me`, um e-mail de agente, ou `none` (sem agente: "novos sem triagem") |
| `service_path` | string | caminho completo de um ramo ou folha; casa com tudo abaixo dele (`1 - Sistemas > Protheus - Módulos` pega todos os módulos) |
| `category` | string[] | `Problema`, `Demanda`, `Outros` |
| `urgency` | string[] | `Baixa`, `Média`, `Alta`, `Urgente` |
| `requester_email` | string | e-mail do solicitante |
| `subject_contains` | string, 3–100 caracteres | trecho do assunto, sem diferenciar maiúsculas |
| `created_after`, `created_before`, `updated_after`, `updated_before` | data ISO | intervalo fechado |
| `include_history` | boolean, padrão `false` | inclui chamados sem atualização há mais de 90 dias (rota `/tickets/past`). Custa uma requisição a mais, por isso o padrão serve para backlog, parados e meus chamados. Ligado automaticamente quando algum filtro de data cai antes dessa janela |
| `order_by` | `last_update` \| `created_at` | padrão `last_update` |
| `order` | `asc` \| `desc` | padrão `desc` (`asc` para "do mais antigo para o mais novo") |
| `limit` | integer 1–50, padrão 20 | linhas devolvidas |
| `offset` | integer ≥ 0, padrão 0 | paginação |
| `response_format` | `concise` \| `detailed` | |

Sem nenhum filtro, a tool recusa (`INVALID_INPUT`) com exemplos. Listar o Movidesk inteiro gasta o limite de requisições e não responde a nenhuma pergunta real.

`include_history` existe porque a busca no histórico custa uma segunda requisição. O caso comum (backlog, parados, meus chamados) só tem chamados recentes; o caso M6 ("uns 6 meses atrás") liga sozinho pelo filtro de data, ou o modelo liga quando não souber a data.

**Contagem.** A API não tem `$count`. A tool busca até 100 chamados, só com campos escalares, numa requisição, e devolve `count` exato quando são menos de 100. Com 100 ou mais, devolve `count: "100+"` e sugere filtros para estreitar. Assim, "quantos" (M5) não custa uma requisição extra.

**Resposta `concise`:** `count`, `returned`, `has_more`, `history_included` e `tickets[]` com uma linha cada: `ticket_number`, `subject` (até 80 caracteres), `status`, `justification`, `service_path`, `owner`, `created_at`, `days_since_update`. `created_at` vai sempre, porque sem ele uma lista ordenada pela abertura não mostra o critério da ordem. Se truncar, termina com uma dica concreta: *"98 chamados. Para estreitar, filtre por `team` ou `service_path`, por exemplo `service_path: \"1 - Sistemas > Protheus - Módulos > FATURAMENTO\"`."*

**Resposta `detailed`:** mais `category`, `urgency`, `requesters`, `created_at` e `last_update`. Ações não vêm na busca, porque a API não as lista; para ler o histórico, use a `get`.

**Erros:** `INVALID_INPUT` (data inválida, intervalo invertido, `subject_contains` curto, categoria ou urgência fora da lista, nenhum filtro), `AGENT_EMAIL_MISSING` (`owner: "me"` sem e-mail configurado), comuns de §7. Filtro válido sem resultado **não é erro**: devolve `count: 0` e lembra que nomes exigem a grafia exata.

## 5. `movidesk_ticket_update`

**Description (para o modelo):**
> Tria ou muda um chamado do Movidesk: status e justificativa, serviço (caminho completo), categoria, urgência, equipe e agente responsável. Por padrão roda em `dry_run`: devolve o diff sem aplicar. Mostre o diff ao dev e só depois chame de novo com `dry_run: false` e o `expected_last_update` recebido. `Resolvido` envia e-mail ao solicitante e fecha o chamado em 24 h. Para registrar uma ação junto com a mudança de status, use `movidesk_ticket_add_action`.

**Parâmetros**

| Nome | Tipo | Regra |
|---|---|---|
| `ticket_number` | integer | obrigatório |
| `status` | string | grafia exata; se o status exige justificativa, mande `justification` junto |
| `justification` | string | só com `status` (a API exige os dois juntos) |
| `service_path` | string | caminho completo de um item **selecionável** do catálogo |
| `category` | string | |
| `urgency` | string | |
| `team` | string | equipe exata |
| `owner` | string | `me` ou e-mail do agente; o agente precisa ser da equipe |
| `dry_run` | boolean, padrão `true` | |
| `expected_last_update` | string | obrigatório quando `dry_run: false`; vem do `dry_run` |

Pelo menos um campo de mudança. Nenhuma lista é enviada (§2).

**Conversões feitas pelo servidor** (decisão C1, §11):
- `service_path` → id do serviço, pela API de Serviços (`/services`), lida uma vez por sessão e guardada em memória. Se o caminho não existir ou não for selecionável, devolve `INVALID_INPUT` com os três caminhos mais parecidos.
- `owner` → id do agente, pela API de Pessoas (`/persons`), também em cache. A API exige `owner` e `ownerTeam` juntos. Se só um dos dois vier, o servidor completa o outro com o valor atual do chamado e mostra isso no diff.

**Resposta (dry_run e aplicado)**

| Campo | Conteúdo |
|---|---|
| `applied` | `false` no `dry_run`, `true` aplicado |
| `ticket_number`, `subject` | para o dev conferir que é o chamado certo |
| `changes[]` | `{field, before, after}`, só o que muda |
| `unchanged[]` | campos pedidos que já tinham esse valor |
| `warnings[]` | efeitos visíveis, ex.: "`Resolvido` envia e-mail ao solicitante e fecha em 24 h", "o agente atual sai porque não é da nova equipe" |
| `expected_last_update` | no `dry_run`, repassar para aplicar. Depois de aplicar, o valor novo, lido do chamado: serve para uma segunda escrita que o dev já aprovou no mesmo chamado, sem outro `dry_run` |
| `next_step` | no `dry_run`: *"Para aplicar, chame de novo com `dry_run: false` e `expected_last_update: \"…\"`."* Depois de aplicar: *"Aplicado e conferido…"* |

Se nada mudar, devolve `applied: false` e `changes: []`, sem chamar o `PATCH`. Repetir uma aplicação é seguro (`idempotentHint`): o segundo `dry_run` sai vazio.

**Erros:** `CONFLICT` (o `last_update` mudou desde o `dry_run`: refazer o `dry_run`), `INVALID_INPUT` (serviço inexistente, categoria ou urgência fora da lista, justificativa sem status, justificativa no campo de status, nada para mudar, `expected_last_update` ausente ao aplicar), `OWNER_NOT_IN_TEAM` (lista as equipes do agente), `API_REJECTED` (a API recusou: repassa a mensagem do Movidesk, ex.: justificativa obrigatória para o status), comuns de §7.

## 6. `movidesk_ticket_add_action`

**Description (para o modelo):**
> Registra uma ação num chamado do Movidesk: `internal` (análise técnica, o solicitante não vê) ou `public` (vai por e-mail ao solicitante). Aceita mudar status e justificativa na mesma operação, como "pedir confirmação ao solicitante e passar para `Aguardando – Retorno do cliente 1`". Por padrão roda em `dry_run` e devolve o texto final e o diff. Mostre ao dev e só aplique com `dry_run: false` e o `expected_last_update`. Uma análise interna e um pedido ao solicitante são duas ações, em duas chamadas.

**Parâmetros**

| Nome | Tipo | Regra |
|---|---|---|
| `ticket_number` | integer | obrigatório |
| `type` | `internal` \| `public` | obrigatório; nomes em vez de 1/2 para não haver troca silenciosa |
| `text` | string, 1–10.000 caracteres | texto puro. O servidor escapa o HTML e converte quebras de linha, porque a API interpreta a descrição como HTML |
| `status`, `justification` | string | opcionais; mesmas regras da `update` |
| `dry_run` | boolean, padrão `true` | |
| `expected_last_update` | string | obrigatório quando `dry_run: false` |

Por que o status vai junto: nos casos medidos (M4, e `Resolvido` com mensagem final), a ação e a mudança de status são um passo só para o dev. Numa requisição só, os dois entram juntos ou nenhum entra, e o limite de requisições rende mais. Serviço, urgência e responsável continuam só na `update`, para que esta tool siga focada em "registrar o que aconteceu".

**Resposta:** `applied`, `ticket_number`, `subject`, `action` (`type`, `text` como ficará, `visible_to_requester: true|false`), `changes[]` de status, `warnings[]` (ex.: "ação pública: o solicitante recebe por e-mail"; "o chamado está `Resolvido`: uma ação pública pode reabri-lo"), `expected_last_update` e `next_step` (como na `update`), e `action_id` quando aplicada, lido do chamado depois do `PATCH`. Se a ação não aparecer na releitura, `action_id` vem `null` com um aviso em `warnings`.

**Erros:** `TICKET_CLOSED` (chamado `Fechado` não aceita ação: sugere abrir um novo citando o número), `CONFLICT`, `INVALID_INPUT` (texto vazio ou longo demais, `justification` sem `status`, justificativa no campo de status), `API_REJECTED`, comuns de §7.

Não idempotente: aplicar duas vezes cria duas ações. A exigência do `expected_last_update` já barra a repetição, porque a primeira aplicação muda o `last_update`.

## 7. Erros

Todo erro volta como resultado de tool com `isError: true`, um `code` estável e um texto em três partes: **o que houve · o que fazer · exemplo**. O texto nunca contém a URL da chamada, porque o token vai na query string.

| `code` | Quando | Texto (resumo) |
|---|---|---|
| `TOKEN_MISSING` | sem `MOVIDESK_API_TOKEN` | O token da API não está configurado. Configure em `/plugin` → `movidesk` → Token da API. Não cole o token no chat. |
| `AGENT_EMAIL_MISSING` | `owner: "me"` sem e-mail | Configure "Seu e-mail no Movidesk" em `/plugin` → `movidesk`, ou passe o e-mail em `owner`. |
| `UNAUTHORIZED` | 401/403 | O Movidesk recusou o token (inválido ou revogado). Gere outro no Movidesk e atualize em `/plugin`. |
| `NOT_FOUND` | chamado inexistente nas duas rotas | Confira o número; se só tiver o assunto, use `movidesk_ticket_search` com `subject_contains`. |
| `INVALID_INPUT` | validação local, inclusive a do schema da tool | Qual parâmetro, por quê, e um exemplo de entrada válida. Violações do schema (tamanho, limites, valores de `Literal`), que o SDK detecta antes da tool, saem no mesmo formato e em português, citando só os nomes dos campos (Fase 8, M6). |
| `RATE_LIMITED` | limite local ou 429 | Limite de 10 requisições por minuto. Aguarde N s antes de chamar de novo (não repita antes, porque a API aumenta o bloqueio). |
| `CONFLICT` | `last_update` mudou | O chamado foi alterado depois do `dry_run`. Rode o `dry_run` de novo e mostre o diff novo ao dev. |
| `TICKET_CLOSED` | ação em `Fechado` | Ver §6. |
| `OWNER_NOT_IN_TEAM` | agente fora da equipe | Lista as equipes do agente, para escolher outra equipe ou outro agente. |
| `API_REJECTED` | 400 do Movidesk | Repassa a mensagem do Movidesk, sem a URL, com o parâmetro provável. |
| `UPSTREAM_ERROR` | 5xx, timeout (15 s), resposta inválida | O Movidesk não respondeu. Tente de novo em alguns minutos; nada foi alterado (ou: confira com `movidesk_ticket_get` se a escrita entrou, quando o timeout foi num `PATCH`). |

## 8. Orçamento de requisições por tarefa da baseline

Para conferir que os fluxos medidos cabem em 10 requisições por minuto.

| Tarefa | Chamadas esperadas | Requisições |
|---|---|---|
| M1 status + última ação | `get` | 1 |
| M2 aguardando TOTVS | `search` (status, justificativa, `service_path`, `order: asc`) | 1 |
| M3 triar e aplicar | `get` → `update` dry_run (cache do get + `/services` 1×) → `update` aplicar (GET + PATCH + GET) | 5 |
| M4 ação interna + status | 1ª mensagem: as duas em `dry_run` (GET, depois cache) · 2ª: aplicar a interna (3) e a pública + `Aguardando` com o `expected_last_update` novo (3) | 1 + 3 + 3 = 7 |
| M5 meu backlog | `search` (`BACKLOG`, `team`, `owner: me`, `order_by: created_at`, `order: asc`, `limit: 3`) + `/persons` se o filtro por e-mail não funcionar direto | 1–2 |
| M6 ticket antigo | `search` (`service_path`, `subject_contains`, `updated_before` → histórico) → `get` | 2 + 1–2 = 3–4 |

## 9. Fora do contrato

- **`movidesk_ticket_create`:** backlog (D5); nenhuma tarefa medida pediu.
- **Resources:** o catálogo de serviços poderia ser um resource, mas a skill já o traz com o significado de cada ramo, que a API não tem. Um segundo catálogo duplicaria o conteúdo e poderia divergir. O servidor usa o `/services` só por dentro, para converter caminho em id e sugerir caminhos parecidos quando errar.
- **Prompts:** os processos disparados pelo dev já são workflows (`/movidesk:triage-ticket`, `/movidesk:ticket-to-dev`), portáveis no Claude Code. Um prompt MCP repetiria o mesmo processo noutro formato.
- **Anexos, exclusão, apontamento de horas, campos adicionais, listas (solicitantes, tags):** fora do escopo do DESIGN.

## 10. A confirmar com o token real

A documentação pública não fecha estes pontos. A implementação 0.1.0 segue a coluna do meio; a da direita diz o que muda se a API não aceitar. Nenhum caso muda o contrato.

| # | Implementado assim | Se a API não aceitar |
|---|---|---|
| V1 | `me`/e-mail → id via `/persons` (em cache) e filtro `owner/id eq '…'` | tentar `owner/email eq '…'` |
| V2 | `contains(tolower(subject), '…')` | `subject_contains` filtra no servidor sobre a página de 100 já buscada, e a resposta avisa que a busca foi parcial |
| V3 | `service_path` → ids do ramo e de tudo abaixo dele (via `/services`), filtro `serviceFirstLevelId eq … or …`. Um mecanismo só, que não depende de quantos níveis os campos de nome cobrem | filtrar por `serviceFirstLevel`/`Second`/`Third` |
| V4 | Janela de 90 dias do `/tickets` (`MOVIDESK_RECENT_WINDOW_DAYS`); a página do `/tickets/past` fala em "D-1" | ajustar a regra de `include_history` à janela real |
| V5 | Trocar só a equipe envia `owner: null` quando o agente atual não é da equipe nova | triagem sem agente mantém o agente atual ou exige `owner` |
| V6 | `/persons` filtrado por `emails/any(e: e/email eq '…')`, com `teams` expandido | ajustar o cliente |
| V7 | Status sem a justificativa exigida: o servidor repassa o 400 do Movidesk (`API_REJECTED`) | o servidor passa a exigir `justification` para `Aguardando` localmente |
| V8 | `PATCH` com `actions: [nova]` **insere** a ação e mantém o histórico (a documentação só diz que listas de solicitantes e apontamentos são substituídas) | **bloqueante:** testar num chamado de teste antes de liberar a `add_action` |
| V9 | `createdBy: {id}` na ação define a autoria (D3) | a autoria fica com o dono do token, que já é o dev (D3) |

Enquanto o token não chega (D7), os testes usam mocks com o formato de resposta documentado, e cada V vira um teste de integração marcado para rodar só com token.

## 11. Decisões (aprovadas no Checkpoint 4a, 2026-12-01)

| # | Decisão | Recomendação |
|---|---|---|
| C1 | Ler a API de Serviços e a de Pessoas por dentro do servidor (só `GET`, em cache, sem tools novas). O DESIGN deixou "outras APIs (pessoas…)" fora do escopo | **Sim.** Sem elas, a `update` não consegue gravar serviço (só aceita id) nem responsável (`owner` exige id). Atualizar a linha "Fora do escopo" do DESIGN para "outras APIs, exceto leitura interna de Serviços e Pessoas" |
| C2 | `add_action` aceita `status`/`justification` junto | **Sim.** Ação e status entram juntos ou nenhum entra, e M4 cabe no limite de requisições |
| C3 | `search` só busca no histórico (`/tickets/past`) com `include_history` ou com filtro de data antigo | **Sim.** Economiza uma requisição no caso comum |
| C4 | `CONFLICT` via `expected_last_update` obrigatório ao aplicar | **Sim.** Barra a aplicação de um diff velho e a ação duplicada |
| C5 | Sem resources nem prompts no MVP | **Sim**, pelos motivos de §9 |
