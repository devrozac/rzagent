# Ações no Movidesk da ROZAC

**Quando ler:** ao redigir ou registrar uma ação interna ou pública num chamado.

Só o que é específico da ROZAC. Boa redação técnica e linguagem clara para o solicitante você já domina.

## Interna × pública

| | Ação interna | Ação pública |
|---|---|---|
| Quem vê | Só a TI | O solicitante, por e-mail |
| Conteúdo | Análise técnica, causa, testes, logs, campos e fontes do Protheus, links de código, próximos passos do time | O que foi feito, o que muda para ele, o que se espera dele |
| Na tool | `type` interna | `type` pública (notifica o solicitante) |

Default: análise vai na interna, pedido ao solicitante vai na pública. Um mesmo pedido do dev pode virar as duas. Nomes de servidor, consultas, campos como `C6_CF` e credenciais ficam fora da pública, porque o solicitante não age sobre eles e o e-mail sai da TI.

## Formato do texto

Texto puro: o Movidesk não renderiza Markdown, e tabela, título `#` ou negrito chegam ao solicitante como símbolos soltos. Use linhas curtas e listas com hífen.

## Ação pública junto com mudança de status

| Mudança | A ação pública diz |
|---|---|
| → `Aguardando – Retorno do cliente 1` | Exatamente o que se espera do solicitante (confirmar, mandar exemplo, testar), numa pergunta que ele consiga responder sem contexto técnico. Ele vai receber lembrete a cada 24 h enquanto não responder |
| → `Resolvido` | O que foi feito e um pedido de confirmação. Avise que, sem resposta, o chamado fecha sozinho em 24 h, e que basta responder discordando para reabrir |
| → `Aguardando – Retorno da TOTVS` | Que o caso depende da TOTVS. Sem prazo, porque a TI não controla a resposta deles |
| → `Cancelado` | O motivo do cancelamento |

Sinal de alerta: mudar para `Aguardando – Retorno do cliente 1` sem ação pública. O lembrete automático chega ao solicitante sem dizer o que fazer.

## Antes de registrar

- [ ] Interna e pública separadas
- [ ] Pública sem jargão nem detalhe interno
- [ ] Pública diz o que se espera do solicitante, quando houver
- [ ] Nenhuma promessa de prazo
- [ ] Texto puro, sem Markdown
- [ ] Rodou com `dry_run` e o dev aprovou o texto
