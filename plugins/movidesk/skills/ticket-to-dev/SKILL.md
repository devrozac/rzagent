---
name: ticket-to-dev
description: "Converte um chamado do Movidesk da TI da ROZAC numa especificação de dev (contexto, reprodução, esperado × atual, sistema afetado, critérios de aceite, dúvidas) num formato fixo, e propõe o próximo passo no chamado: ação interna com o resumo, ou perguntas ao solicitante quando falta informação."
disable-model-invocation: true
argument-hint: "<número do chamado> [observação, ex.: \"procura no código\"]"
allowed-tools: mcp__plugin_movidesk_movidesk__movidesk_ticket_get
metadata:
  version: 0.1.0
---

# Chamado para especificação de dev

Pedido do dev: `$ARGUMENTS`

A especificação de dev transforma o que o solicitante escreveu num trabalho que o time consegue executar e verificar. Escrever a spec você já sabe; este workflow fixa o formato, para que todas as specs do time se pareçam, e fecha o ciclo no Movidesk, para que o chamado registre o que foi decidido.

## Passos

Copie o checklist e marque à medida que avança:

```
- [ ] 1. Chamado lido, com todas as ações
- [ ] 2. Código consultado (só se pedido)
- [ ] 3. Spec preenchida no template
- [ ] 4. Spec validada
- [ ] 5. Próximo passo proposto
- [ ] 6. Ação registrada depois do ok (se o dev quiser)
```

### 1. Ler o chamado

Chame `movidesk:movidesk_ticket_get` com o número de `$ARGUMENTS` e `response_format: "detailed"`. A spec precisa do histórico inteiro: a ação interna de ontem costuma ter a reprodução ou a hipótese que o assunto não tem.

- **Sem número, mas com o texto do chamado colado:** escreva a spec a partir do texto e, no passo 5, só sugira o próximo passo, porque sem número não há onde registrar.
- **Sem número e sem texto:** peça o número.
- **Tool indisponível ou token não configurado:** diga que o MCP `movidesk` não está acessível, oriente a configurar o token em `/plugin` → `movidesk` e ofereça seguir com o texto colado. O token nunca vem pelo chat: na API do Movidesk ele vai na URL e ficaria no transcript.
- **`NOT_FOUND`:** confirme o número com o dev.

### 2. Consultar o código (só se o dev pedir)

Se `$ARGUMENTS` pedir busca no código, ou o dev pedir depois, localize no repositório atual onde o comportamento descrito acontece. Quando for preciso varrer o repo (vários termos, várias pastas, leitura de muitos arquivos), delegue ao subagente `Explore` e peça só caminhos e trechos relevantes, para a varredura não encher esta conversa. Uma ou duas buscas pontuais, como um campo citado no chamado (`C6_CF`), você pode fazer direto. Os achados entram como hipótese, com o arquivo citado, e não como causa confirmada. Sem pedido, não busque: a spec boa sai do chamado, e varrer o repo gasta tempo do dev.

### 3. Preencher a spec

Use [assets/dev-spec.md](assets/dev-spec.md) e mantenha a ordem e os títulos das seções.

- **Só o que está no chamado ou no código.** O que você deduziu vai em "Hipóteses", e o que ninguém disse vai em "Dúvidas". Requisito inventado vira retrabalho quando o solicitante não reconhecer o que foi entregue.
- **`Problema`** (funcionava e parou, ou está errado): "Reprodução" com passos e dados reais do chamado (pedido, NF, usuário, data).
- **`Demanda`** (pedido novo): troque "Reprodução" por "Necessidade", com quem precisa, o quê e para quê.
- **Chamado vago** ("melhorar a tela", "está ruim"): não preencha esperado × atual nem critérios com suposição. Escreva o que se sabe, e as dúvidas viram a parte principal da spec.

### 4. Validar a spec

Confira antes de mostrar. Se algum item falhar, corrija e confira de novo:

```
- [ ] Cada critério de aceite é verificável por alguém de fora (dado de entrada + resultado esperado)
- [ ] Nada em "Esperado × atual" ou nos critérios que não esteja no chamado
- [ ] Hipóteses marcadas como hipóteses, com a origem (ação de quem, ou arquivo)
- [ ] Dúvidas separadas: para o solicitante (linguagem dele) e para o time (técnicas)
- [ ] Serviço do chamado citado pelo caminho completo, como veio da tool
```

### 5. Propor o próximo passo no Movidesk

Escolha um caminho e proponha ao dev, no fim da spec:

| Situação | Próximo passo |
|---|---|
| Spec completa e o time vai trabalhar agora | Ação interna com o resumo da spec; status `Em atendimento`, se ainda não estiver |
| Falta informação que só o solicitante tem | Ação pública com as dúvidas para o solicitante, em linguagem simples, com status `Aguardando` e justificativa `Aguardando – Retorno do cliente 1`. Opcional: ação interna com o rascunho da spec |
| Spec completa, mas não entra no ciclo atual | Ação interna com o resumo; status `BACKLOG` |

A ação pública é necessária quando o chamado vai para `Aguardando`: o lembrete automático de 24 h chega ao solicitante sem dizer o que se espera dele. Para redigir as ações, use a skill de conhecimento `movidesk:handling-movidesk-tickets`, que traz as regras de ação interna × pública da ROZAC.

O texto das ações é texto puro: o Movidesk não renderiza Markdown. Use linhas curtas e listas com hífen, sem tabelas, títulos `#` ou negrito.

### 6. Registrar (só depois do ok)

Se o dev aceitar, chame `movidesk:movidesk_ticket_add_action` sem `dry_run` (o padrão é `true`), com o status na mesma chamada quando houver mudança. Status e justificativa vão em campos separados (`status: "Aguardando"`, `justification: "Aguardando – Retorno do cliente 1"`).

O ok do passo 5 vale para o rascunho que o dev leu. Se o `dry_run` devolver o mesmo texto e a mesma mudança de status, aplique com `dry_run: false` e o `expected_last_update`. Se trouxer algo que o rascunho não mostrava (outro status, um aviso como "uma ação pública pode reabrir o chamado", um erro que obrigou a mudar o texto), mostre e peça o ok de novo.

- **Duas ações** (interna + pública): são duas chamadas, com um ok só. Aplique a primeira e use o `expected_last_update` devolvido por ela para aplicar a segunda.
- **`CONFLICT`:** alguém mexeu no chamado; refaça o `dry_run` e peça o ok de novo.
- **`TICKET_CLOSED`:** o chamado está `Fechado`; sugira abrir um novo citando o número.
- **Dev recusou:** a spec fica só no chat. Não registre nada.

## Formato da resposta

A spec preenchida e, abaixo dela, o próximo passo proposto com a pergunta de confirmação. Se o dev pedir para salvar a spec num arquivo, pergunte onde: o plugin não define pasta para specs.
