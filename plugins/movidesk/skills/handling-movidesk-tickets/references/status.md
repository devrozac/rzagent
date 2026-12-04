# Status, justificativas e gatilhos do Movidesk da ROZAC

**Quando ler:** ao explicar um status ou justificativa, ao mudar o status de um chamado, ao filtrar por status, ou quando perguntarem o que acontece depois de `Resolvido`.

Os nomes estão com a grafia exata da tela. Filtros na API comparam o nome literalmente.

## Ciclo do chamado (default)

`Novo` (sem responsável) → triagem → `BACKLOG` (se não entra agora) ou `Em atendimento` → `Aguardando` + justificativa (quando depende de alguém) → `Resolvido` ou `Cancelado` → `Fechado` (automático).

## Status por status base

Relatórios e filtros agrupam pelo status base; o agente vê o nome do status.

| Status base | Status | Uso na ROZAC |
|---|---|---|
| Novo | `Novo` | Recém-aberto, sem responsável, esperando triagem |
| Novo | `BACKLOG` | Fora do ciclo atual. Cada área tem seu painel de backlog |
| Novo | `Agendado` | (a confirmar) |
| Em atendimento | `Em atendimento` | Atendimento em andamento |
| Em atendimento | `A COMPILAR` | (a confirmar) |
| Em atendimento | `Compras` | (a confirmar). Também é serviço |
| Parado | `Aguardando` | Depende de terceiros. Único status que **exige justificativa** |
| Parado | `Aprovação Resolvido` | Chamado aprovado/finalizado |
| Parado | `Pausado`, `PRIORIZAR` | (a confirmar) |
| Parado | `Impressoras`, `Telefonia` | (a confirmar). Também são serviços |
| Resolvido | `Resolvido` | O agente concluiu. O solicitante pode aceitar, recusar ou não responder |
| Cancelado | `Cancelado` | O agente cancelou |
| Fechado | `Fechado` | Encerramento definitivo, normalmente automático |

`Resolvido`, `Cancelado` e `Fechado` aparecem em "Encerrar o ticket com o status", não no dropdown principal. `Cancelado` e `Resolvido` vão **sem justificativa**: o campo só aceita nomes da lista, e a lista só tem as de `Aguardando`. O motivo (duplicado, aberto por engano, resolvido em outro chamado) vai no texto de uma ação, com `movidesk:movidesk_ticket_add_action` e o status na mesma chamada. `Concluído` e `Não concluído` aparecem no filtro de busca da tela, mas **não são status**: são agrupadores, e filtrar por eles na API não traz nada.

`Impressoras`, `Telefonia` e `Compras` também existem como serviço. Para classificar um chamado, use o serviço, não o status, porque o status muda durante o atendimento e o serviço não.

## Justificativas de `Aguardando`

| Justificativa | Quando usar |
|---|---|
| `Aguardando – Retorno do cliente 1` | Depende do solicitante (validação, informação). Use esta ao mover o chamado |
| `Aguardando – Retorno do cliente 2` | Mesmo significado. É o gatilho que alterna para ela |
| `Aguardando – Retorno da TOTVS` | Depende da TOTVS. Aparece no painel `CHAMADOS TOTVS` |
| `Aguardando – Sem Resposta a 2 dias!` | (a confirmar) |

**O "2" não é segunda cobrança nem escalonamento.** Enquanto o chamado está em `Aguardando`, o gatilho "Chamado aguardando interação" manda um lembrete ao solicitante a cada 24 h e troca a justificativa de "Retorno do cliente 1" para "2" e vice-versa. Por isso uma busca por "esperando o solicitante" precisa das duas justificativas.

## Gatilhos automáticos

| Gatilho | Efeito |
|---|---|
| "Chamado aguardando interação - envia e-mail a cada 24 horas" | Lembrete ao solicitante a cada 24 h em `Aguardando`, alternando a justificativa 1 ↔ 2 |
| "Mudar para Fechado tickets Resolvidos que não forem aceitos pelo cliente em até 24 horas" | `Resolvido` vira `Fechado` 24 h depois, se o solicitante não responder |
| "Chamado sem resposta a mais de 24 horas" | Encerramento por falta de resposta. Efeito exato (a confirmar): não diga que o chamado fecha sozinho em `Aguardando` |
| Aviso ao responsável | E-mail ao responsável quando o solicitante inclui ou edita uma ação |

## Depois de `Resolvido`

- O solicitante recebe o e-mail de resolução e pode fechar na hora ("Fechado pelo Cliente").
- Se responder discordando, o chamado é **reaberto**.
- Sem resposta, vira `Fechado` em **24 h**.
- `Fechado` não aceita nova ação. A única saída é "Reabrir ticket" na tela. Por isso, quem precisar registrar algo depois deve fazer isso antes das 24 h ou reabrir.

Sinal de alerta: mover para `Resolvido` algo que ainda depende do solicitante. Em 24 h fecha e a conversa se perde; use `Aguardando – Retorno do cliente 1`.

## Painéis

| Painel | Equivale a |
|---|---|
| `NOVOS` | `Novo` sem responsável |
| `NOVOS - INFRA`, `NOVOS - ERP \| SISTEMAS`, `NOVOS - WEB \| PORTAL` | `Novo` por área |
| Backlog INFRA, ERP\|SISTEMAS, WHATSAPP BOT, PORTAL | `BACKLOG` por área |
| `CHAMADOS TOTVS` | `Aguardando` + `Aguardando – Retorno da TOTVS` |

## SLA

Os campos de 1ª resposta, vencimento e previsão de solução existem no formulário, mas estão vazios: **o SLA não é aplicado**. Não cite SLA pausado, vencido ou prazo de solução.
