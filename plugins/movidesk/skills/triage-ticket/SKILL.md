---
name: triage-ticket
description: "Tria um chamado do Movidesk da TI da ROZAC: lê o chamado, propõe Serviço, Categoria, Urgência e equipe responsável com uma linha de justificativa cada, mostra o diff em dry_run e aplica só depois do ok do dev."
disable-model-invocation: true
argument-hint: "<número do chamado> [observação, ex.: \"e atribui a mim\"]"
allowed-tools:
  - mcp__plugin_movidesk_movidesk__movidesk_ticket_get
  - Read(${CLAUDE_PLUGIN_ROOT}/skills/**)
metadata:
  version: 0.1.1
---

# Triar chamado

Pedido do dev: `$ARGUMENTS`

Triagem é preencher os quatro campos do chamado (Serviço, Categoria, Urgência, Responsável) com os valores do catálogo `Suporte TI - ROZAC`. O dev quer os campos aplicados no Movidesk, não a solução do chamado, então a resposta fica curta.

## Passos

Copie o checklist e marque à medida que avança:

```
- [ ] 1. Chamado lido
- [ ] 2. Catálogo carregado
- [ ] 3. Proposta montada e validada
- [ ] 4. Dúvidas resolvidas com o dev
- [ ] 5. dry_run mostrado
- [ ] 6. Aplicado depois do ok
```

### 1. Ler o chamado

Chame `movidesk:movidesk_ticket_get` com o número de `$ARGUMENTS` e `response_format: "concise"`.

- **Sem número, mas com o texto do chamado colado:** trie a partir do texto e pule os passos 5 e 6, porque sem número não há o que aplicar. Diga isso no fim.
- **Sem número e sem texto:** peça o número.
- **Tool indisponível ou token não configurado:** diga que o MCP `movidesk` não está acessível, oriente a configurar o token em `/plugin` → `movidesk`, e ofereça triar a partir do texto colado. O token nunca vem pelo chat: na API do Movidesk ele vai na URL e ficaria no transcript.
- **`NOT_FOUND`:** confirme o número com o dev. Não chute outro.
- **Chamado `Resolvido`, `Cancelado` ou `Fechado`:** avise o status e pergunte se a triagem ainda faz sentido antes de seguir. Mexer num chamado encerrado raramente é o que o dev quer, e `Fechado` não aceita mudança.

### 2. Carregar o catálogo

Leia `${CLAUDE_PLUGIN_ROOT}/skills/handling-movidesk-tickets/references/service-catalog.md`, o catálogo da skill de conhecimento `movidesk:handling-movidesk-tickets`. Os valores válidos de Serviço, Categoria, Urgência e equipe, e os critérios para escolher cada um, estão lá, e só lá: o modelo sem o catálogo inventa campos de ITIL (Incidente, P1, N2) que não existem no Movidesk da ROZAC e quebram o `update`.

### 3. Montar e validar a proposta

Preencha [assets/triage-proposal.md](assets/triage-proposal.md) com os critérios do catálogo. O que é próprio deste workflow:

- **Agente:** fica vazio, como o catálogo manda, exceto se o dev pediu em `$ARGUMENTS` ("e atribui a mim" → `owner: "me"`).
- **Status:** não muda. O chamado triado continua no painel `NOVOS` da área até o time decidir entre `BACKLOG` e `Em atendimento`. Mude só se o dev pedir.
- **Campo já preenchido e correto:** mantenha e mostre como "mantém". Retriar só o que está errado evita mexer à toa no histórico.

Antes de mostrar, confira a proposta item a item contra o "Checklist da classificação" do catálogo. Se algum item falhar, corrija e confira de novo.

### 4. Resolver dúvidas antes do dry_run

Nos casos em que o catálogo manda perguntar (portal ambíguo, módulo fora do catálogo), ou quando o chamado não tem informação para nenhum serviço, pergunte ao dev em vez de escolher. No portal ambíguo, liste os ramos com a equipe de cada um.

Junte as dúvidas numa pergunta só, com a proposta do resto já montada: o dev responde uma vez, e o `dry_run` já sai com os valores certos.

### 5. Mostrar o diff

Chame `movidesk:movidesk_ticket_update` só com os campos que mudam, sem `dry_run` (o padrão é `true`). Mostre ao dev a proposta (template) e, abaixo, o diff devolvido e os `warnings`, e peça o ok.

Se a tool recusar:

| Erro | O que fazer |
|---|---|
| `INVALID_INPUT` de serviço | A resposta traz os caminhos mais parecidos. Escolha o que bate com o critério do catálogo e refaça o `dry_run`; se mais de um servir, pergunte |
| `OWNER_NOT_IN_TEAM` | Mostre as equipes do agente e pergunte se muda a equipe ou deixa sem agente |
| `API_REJECTED` | Repasse a mensagem do Movidesk e ajuste o campo que ela apontar |

### 6. Aplicar

Depois do ok, chame de novo com `dry_run: false` e o `expected_last_update` do `dry_run`. Se o dev mudou algum campo na resposta, refaça o `dry_run` com o campo novo e peça o ok de novo: o que foi aplicado precisa ser o que o dev viu.

- **`CONFLICT`:** alguém mexeu no chamado depois do `dry_run`. Refaça o `dry_run`, mostre o diff novo e peça o ok de novo.
- **Aplicado:** responda em uma linha com o número do chamado e os campos aplicados.

## Formato da resposta

O template preenchido, o diff e a pergunta de confirmação. Sem diagnóstico técnico, "ações imediatas" ou sugestão de solução: quem tria quer os campos, e o resto atrasa a leitura.
