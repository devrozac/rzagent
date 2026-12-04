---
name: handling-movidesk-tickets
description: "Conhece o processo de atendimento da TI da ROZAC no Movidesk e o uso das tools do MCP movidesk. Traz a grafia exata e o significado dos status e justificativas (BACKLOG, Aguardando – Retorno do cliente 1/2, Retorno da TOTVS, Resolvido, Fechado), o catálogo de serviços Suporte TI - ROZAC (Sistemas/Protheus, Suporte Geral, Infraestrutura, Portal, IA), categorias, urgências e equipes. Use quando o dev falar de chamados, tickets, backlog, painéis ou pendências com a TOTVS, mesmo sem citar o Movidesk; ao classificar ou mudar o status de um chamado; ao buscar chamados com as tools movidesk_ticket_*; ou ao redigir uma ação pública que depende do processo. Não ensina a escrever especificação de dev nem conhece outros service desks (Jira, GLPI)."
license: UNLICENSED
metadata:
  version: 0.1.2
---

# Chamados do Movidesk da ROZAC

Na TI da ROZAC, "chamado", "ticket", "backlog" e "pendência com a TOTVS" moram no Movidesk, sob o catálogo `Suporte TI - ROZAC`. O processo da ROZAC difere do Movidesk genérico e do ITIL, então os valores dos campos vêm desta skill, não de padrões de mercado.

## Regras

- **Nada de ITIL, P1/P2, N1/N2 ou prazos de SLA.** A ROZAC não usa esses campos e o SLA não está sendo aplicado. Um valor plausível, mas inexistente, quebra a triagem e o filtro na API. Os campos e valores válidos estão em [references/service-catalog.md](references/service-catalog.md).
- **Grafia exata da tela, entre crases:** `BACKLOG`, `Aguardando – Retorno do cliente 1` (com travessão). A API compara nomes literalmente, e qualquer diferença de maiúscula, espaço ou traço devolve zero resultados.
- **Serviço é o item da árvore do catálogo, citado pelo caminho completo** (`1 - Sistemas > Protheus - Módulos > FATURAMENTO`). Não é "o serviço de software" nem o repositório. Nomes como `Melhorias`, `Portal` e `Outros` se repetem em ramos diferentes, então só o caminho completo identifica o item.
- **Portal tem três ramos.** Se a descrição não deixar claro qual portal é, mostre as opções e peça confirmação em vez de escolher. Errar o ramo manda o chamado para a equipe errada.
- **O que está marcado "(a confirmar)" nas referências não foi validado com o time.** Diga o nome e que o uso não está confirmado. Inventar o significado espalha um processo que não existe.
- **Não prometa prazo.** As únicas cadências automáticas são as dos gatilhos de 24 h (ver [references/status.md](references/status.md)).
- **O token da API nunca passa pelo chat.** Na API do Movidesk ele vai na URL, então colar o token, ou montar um `curl` com ele, deixa a credencial no transcript. Se as tools não estiverem disponíveis ou o token não estiver configurado, oriente o dev a configurar o plugin (`/plugin` → `movidesk` → token da API) ou a colar o texto do chamado.
- **Nunca invente número, status ou histórico de chamado.** Sem acesso, diga que não tem acesso e peça o texto.

## Roteamento

- Classificando um chamado ou perguntando em qual serviço algo entra? → leia [references/service-catalog.md](references/service-catalog.md).
- Explicando um status, justificativa, gatilho ou o que acontece depois de `Resolvido`? Mudando o status? Filtrando por status? → leia [references/status.md](references/status.md).
- Redigindo ação pública ou ação interna? → leia [references/writing-actions.md](references/writing-actions.md).
- Triagem completa com aplicação no Movidesk: o dev pode disparar `/movidesk:triage-ticket <número>`. Spec de dev a partir do chamado: `/movidesk:ticket-to-dev <número>`. Sugira o workflow quando o pedido for exatamente esse processo.

## Usando as tools do MCP `movidesk`

**Cada recorte do pedido vira um filtro, e os filtros se somam numa busca só.** "Chamados de Protheus esperando a TOTVS" é justificativa `Aguardando – Retorno da TOTVS` **e** `service_path` do ramo `1 - Sistemas > Protheus - Módulos`. Sem um dos filtros, a lista traz chamados que o dev não pediu. O que define a área é o serviço, não o assunto: um chamado de `Portal` cujo assunto cita o Protheus continua sendo de Portal.

| Pedido do dev | Tool e filtro |
|---|---|
| "status / última ação do chamado 4821" | `movidesk:movidesk_ticket_get` com o número. Chamados com mais de 90 dias são encontrados do mesmo jeito; a tool resolve isso |
| "um chamado de uns 6 meses atrás sobre…" | `movidesk:movidesk_ticket_search` com `subject_contains` e um filtro de data; data antiga inclui o histórico sozinha. Sem data, passe `include_history: true`, porque por padrão a busca só olha os últimos 90 dias |
| "parados esperando a TOTVS", "painel CHAMADOS TOTVS" | `movidesk:movidesk_ticket_search` com status `Aguardando` + justificativa `Aguardando – Retorno da TOTVS` |
| "esperando o usuário responder" | status `Aguardando` + **as duas** justificativas `Aguardando – Retorno do cliente 1` e `2` (o gatilho alterna entre elas) |
| "backlog de ERP/Sistemas", "backlog do portal" | status `BACKLOG` + equipe da área (a equipe segue o 1º nível do serviço) |
| "atribuídos a mim", "meus chamados" | filtro de responsável `me` (usa o e-mail configurado no plugin) |
| "chamados de Protheus", "de faturamento" | filtro de serviço pelo caminho completo do ramo ou da folha |
| "novos sem triagem" | status `Novo` sem responsável |
| triar, mudar status | `movidesk:movidesk_ticket_update`: rode primeiro com `dry_run` (padrão), mostre o diff ao dev e só aplique depois do ok, repassando o `expected_last_update` |
| registrar análise ou responder ao solicitante | `movidesk:movidesk_ticket_add_action`: interna para análise técnica, pública para o solicitante (ele recebe por e-mail); aceita a mudança de status na mesma chamada; também com `dry_run` primeiro |

O `dry_run` e a confirmação existem porque as escritas são visíveis: a ação pública vira e-mail, e `Resolvido` dispara o fechamento automático em 24 h.

Um pedido que mistura análise técnica com algo que o solicitante precisa fazer vira **duas ações**: a interna com a análise e a pública com o pedido, em linguagem simples. A mudança para `Aguardando` sem a ação pública deixa o solicitante sem saber o que se espera dele.

## Formato das respostas

- Classificação: os quatro campos (Serviço, Categoria, Urgência, Responsável), cada um com uma linha de justificativa. Suposições, como a urgência inferida, aparecem marcadas como suposição.
- Status: o nome exato, o que significa na ROZAC e o que acontece em seguida.
- Sem seções de "ações imediatas", diagnóstico técnico ou checklist que o dev não pediu. Quem tria quer os campos, não a solução do chamado.
