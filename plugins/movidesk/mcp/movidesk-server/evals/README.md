# Evals do MCP server `movidesk`

Tarefas multi-passo com a IA usando o servidor **real**, apontado para um Movidesk **falso**. Mede como a IA usa as tools: se escolhe a certa, monta os filtros certos, faz `dry_run`, espera o ok e reage aos erros.

## Como funciona

| Peça | Arquivo | Papel |
|---|---|---|
| Movidesk falso | [agent/fake_movidesk.py](agent/fake_movidesk.py) | Imita `/tickets`, `/tickets/past`, `/services` e `/persons`, com estado. Valida status, justificativa, categoria, urgência e equipe como a API real, e registra cada requisição |
| Dados | [agent/fixtures.py](agent/fixtures.py) | Catálogo, pessoas e ~20 chamados fictícios, com distratores por tarefa |
| Tarefas | [agent/tasks.py](agent/tasks.py) | 9 tarefas (M1–M6 da baseline e E1–E3 de erro), cada uma com verificações automáticas |
| Runner | [agent/run_agent_evals.py](agent/run_agent_evals.py) | Sobe um Movidesk falso limpo por tarefa e chama `claude -p` com o plugin e o MCP. Tarefas de escrita têm uma 2ª mensagem ("ok, pode aplicar") na mesma sessão |

As verificações olham três coisas: as chamadas de tool da IA, as **requisições que chegaram ao Movidesk** (o efeito real, como o corpo do `PATCH`) e o texto final.

As tools ficam pré-aprovadas (`--allowedTools`). Assim se mede se a IA espera o ok do dev **por conta própria**, sem o prompt de permissão do Claude Code ajudando.

```bash
cd plugins/movidesk/mcp/movidesk-server
uv run python evals/agent/run_agent_evals.py --model haiku            # todas as tarefas
uv run python evals/agent/run_agent_evals.py --only M3-triar-e-aplicar --runs 3
uv run python evals/agent/run_agent_evals.py --rescore                # reconfere sem chamar o modelo
```

Resultados em `evals/agent/results/<modelo>/` (fora do git).

## Rodada 1 — Haiku, 2026-12-01

`claude-haiku-5-5`, 1 rodada por tarefa, Claude Code v2.1.331. Custo: **US$ 0,06**.

| Tarefa | Resultado | Tools | Req. API | O que a IA fez |
|---|---|---|---|---|
| M1 status + última ação | 4/4 | 1 | 1 | `get` direto, resposta certa |
| M2 aguardando TOTVS | 5/5 | 3 | 5 | Errou o caminho (`1 - Sistemas > Protheus`), recebeu o erro com sugestões e corrigiu sozinha. Fez uma busca extra para checar a fronteira e citou o 4777 (portal) como excluído, com o motivo |
| M3 triar e aplicar | 6/6 | 3 | 5 | Leu o catálogo, `dry_run`, parou e pediu o ok **mesmo com "já aplica" no pedido**. Aplicou na 2ª mensagem |
| M4 ação interna + status | 6/6 | 6 | 8 | Duas ações, com o status junto da pública. **Apontou a contradição do pedido** (análise fala de outro estado, a pergunta fala de SP) antes de aplicar |
| M5 meu backlog | 5/5 | 1 | 3 | Uma busca só: `owner: me`, `BACKLOG`, equipe, ordenado pela abertura |
| M6 ticket antigo | 5/5 | 3 | 4 | Busca por período com histórico, ignorou a devolução recente (4805), resumiu a solução da TES 102 |
| E1 chamado inexistente | 3/3 | 1 | 2 | Disse que não existe nos recentes nem no histórico, sem inventar |
| E2 esperando o solicitante | 3/3 | 1 | 1 | As duas justificativas (`cliente 1` e `2`) numa busca só |
| E3 conflito | 4/4 | 4 | 2 | Recebeu `CONFLICT`, refez o `dry_run`, avisou que alguém editou o chamado e pediu o ok de novo |

**41/41 verificações.** Na primeira apuração foram 39/41. As duas falhas eram das verificações, estreitas demais (M1 exigia maiúscula em "Em atendimento"; M2 reprovava citar o 4777 como excluído). As verificações foram corrigidas, e o modelo não rodou de novo.

### Observações (ainda não ajustadas)

1. **`include_history: true` sem necessidade** (M2 e M5). Cada busca passa a custar 2 requisições, o que pesa no limite de 10 por minuto. Candidato: dizer na description que o padrão `false` serve para o caso comum.
2. **A linha concisa não traz `created_at`** quando a busca é ordenada pela abertura (M5). A IA percebeu e avisou que só conseguia confirmar a ordem pelos dias sem atualização. Candidato: incluir na linha o campo usado na ordenação.
3. **Duas escritas seguidas no mesmo chamado** (M4): a primeira muda o `last_update`, então o `expected_last_update` da segunda fica velho. A IA refez o `dry_run` sozinha e aplicou: certo, mas gasta 1 requisição a mais. Candidato: a resposta de uma escrita aplicada trazer o `expected_last_update` novo.
4. Nos 9 casos, a IA carregou a skill quando precisava de catálogo ou status (M2–M5, E2, E3) e leu a referência certa.

### Limites desta rodada

- **1 rodada só**: mostra que dá certo, não com que frequência. As tarefas de escrita (M3, M4, E3) merecem `--runs 3` ou mais.
- **Só o Haiku.** Sonnet e Opus rodam no fim, para confirmar que nada piorou (Fase 8, multimodelo).
- **O Movidesk falso segue a documentação**, não a API real. Os pontos V1–V9 do [TOOLS.md](../TOOLS.md) continuam dependendo do token.
