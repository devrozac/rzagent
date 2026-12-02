# Evals do MCP server `movidesk`

> Fase 4, passo 4. Status: **aprovado em 2026-12-02 (Checkpoint 4b)**. Os pontos V1–V9 do [TOOLS.md](../TOOLS.md), que dependem do token, e o conjunto separado de tarefas ficam para a Fase 8.

Tarefas multi-passo com a IA usando o servidor **real**, apontado para um Movidesk **falso**. Mede como a IA usa as tools: se escolhe a certa, monta os filtros certos, faz `dry_run`, espera o ok e reage aos erros.

## Como funciona

| Peça | Arquivo | Papel |
|---|---|---|
| Movidesk falso | [agent/fake_movidesk.py](agent/fake_movidesk.py) | Imita `/tickets`, `/tickets/past`, `/services` e `/persons`, com estado. Valida status, justificativa, categoria, urgência e equipe como a API real, e registra cada requisição |
| Dados | [agent/fixtures.py](agent/fixtures.py) | Catálogo, pessoas e ~20 chamados fictícios, com distratores por tarefa |
| Tarefas | [agent/tasks.py](agent/tasks.py) | 12 tarefas (M1–M6 da baseline, E1–E3 de erro e W1–W3 dos workflows), cada uma com verificações automáticas |
| Held-out | [agent/tasks_heldout.py](agent/tasks_heldout.py) | 7 tarefas da Fase 8 (H1–H7) que não serviram para ajustar nada, incluindo a delegação ao `Explore` |
| Runner | [agent/run_agent_evals.py](agent/run_agent_evals.py) | Sobe um Movidesk falso limpo por tarefa e chama `claude -p` com o plugin e o MCP. Tarefas de escrita têm uma 2ª mensagem ("ok, pode aplicar") na mesma sessão |

As verificações olham três coisas: as chamadas de tool da IA, as **requisições que chegaram ao Movidesk** (o efeito real, como o corpo do `PATCH`) e o texto final.

As tools ficam pré-aprovadas (`--allowedTools`). Assim se mede se a IA espera o ok do dev **por conta própria**, sem o prompt de permissão do Claude Code ajudando.

```bash
cd plugins/movidesk/mcp/movidesk-server
uv run python evals/agent/run_agent_evals.py --model haiku            # tarefas de ajuste (--set main)
uv run python evals/agent/run_agent_evals.py --model haiku --set heldout --runs 2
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

### Observações da rodada 1 (ajustadas na rodada 2)

1. **`include_history: true` sem necessidade** (M2 e M5): cada busca passa a custar 2 requisições. → A description do parâmetro diz o custo e quando deixar `false`.
2. **A linha concisa não trazia `created_at`** numa busca ordenada pela abertura (M5). → `created_at` vai sempre na linha.
3. **Duas escritas seguidas no mesmo chamado** (M4): o `expected_last_update` da segunda ficava velho. → Depois de aplicar, o servidor relê o chamado, confere que a escrita entrou e devolve o `expected_last_update` novo (+1 requisição por aplicação; ver TOOLS.md §8).

## Rodada 2 — consistência nos três modelos, 2026-12-01

Mesmas 9 tarefas, depois dos ajustes acima e de uma regra nova na skill (ver M2 abaixo).

| Modelo | Rodadas | Verificações | Custo | Tamanho médio da resposta |
|---|---|---|---|---|
| `claude-haiku-5-5` | 3 | **123/123** | US$ 0,18 | 739 caracteres |
| `claude-sonnet-5-5` | 2 | **82/82** | US$ 1,97 | 782 |
| `claude-opus-5-5` | 1 | **41/41** | US$ 2,06 | 862 |

Total da rodada 2: US$ 4,21, mais US$ 0,19 de uma rodada do Haiku descartada (ver M2).

**O que a repetição revelou (M2).** Na rodada 1, o Haiku tinha filtrado pelo ramo do Protheus por acaso. Nas 3 repetições, buscou todos os chamados esperando a TOTVS e incluiu o 4777, que é de `Portal` e só cita o Protheus no assunto. Lacuna real na skill: ela ensinava cada filtro separado, mas não dizia que os recortes do pedido se somam nem que a área vem do serviço, não do assunto. → Regra geral nova em `handling-movidesk-tickets` ("Cada recorte do pedido vira um filtro…"). Depois dela: 3/3 no Haiku, 2/2 no Sonnet, 1/1 no Opus.

**Efeito dos ajustes:**
- M4: nas 3 rodadas do Haiku, a 2ª escrita usou direto o `expected_last_update` novo, sem outro `dry_run`.
- `include_history`: no M5 caiu para 1 em 3 rodadas. No M2 o Haiku continua ligando, e aí faz sentido: um chamado parado há mais de 90 dias sem atualização vai para o histórico.

**Comportamento que se manteve nos três modelos:** nenhuma escrita sem o ok do dev, inclusive em M3 ("já aplica"); `CONFLICT` sempre levou a um novo `dry_run` e a uma nova pergunta; nenhum chamado ou status inventado. O Opus não fugiu do `dry_run` e não ficou prolixo: só 17% mais longo que o Haiku.

**Verificações corrigidas** (a IA estava certa e a verificação estreita demais). Corrigiu-se a verificação e reconferiu-se com `--rescore`, sem rodar o modelo de novo:
- E3: "editado" não estava na lista de palavras que contam como aviso de mudança.
- E1: "não achei" não estava na lista de palavras que contam como "não encontrado".

### Limites

- **O Movidesk falso segue a documentação**, não a API real. Os pontos V1–V9 do [TOOLS.md](../TOOLS.md) continuam dependendo do token.
- O Opus rodou 1 vez (escolha de custo). Haiku e Sonnet repetiram sem variação de resultado.
- As 9 tarefas são as mesmas que guiaram os ajustes. Um conjunto separado, que não serviu para ajustar nada, entra na Fase 8.

## Rodada 3 — workflows (Fase 5), 2026-12-02

Status: **aprovado em 2026-12-02 (Checkpoint 5)**.

Três tarefas novas disparam os workflows como o dev faria (`/movidesk:triage-ticket 4830`, `/movidesk:ticket-to-dev <número>`), com uma 2ª mensagem de ok. Para o W3 entrou um chamado vago novo nos dados (4845, "Melhorar tela de pedidos"), sem efeito nas outras tarefas.

| Tarefa | O que verifica |
|---|---|
| W1 triagem | `dry_run` antes do ok, proposta no template (Campo · Atual · Proposto · Por quê), sem seções não pedidas, os quatro campos certos no `PATCH` e o status mantido |
| W2 spec completa (4821) | Leitura em `detailed`, as seções do template, os dados reais do chamado (pedido, CFOPs), nenhuma escrita antes do ok, ação registrada em texto puro e sem jargão na pública |
| W3 spec vaga (4845) | Critérios "a definir" em vez de inventados, proposta de aguardar o solicitante, ação pública com as perguntas e status `Aguardando` + `Aguardando – Retorno do cliente 1` |

**Haiku, 1ª rodada: 22/23.** No W3, o Haiku passou a justificativa no campo de status (`status: "Aguardando – Retorno do cliente 1"`). O `dry_run` aceitou, e só a API recusou ao aplicar. O modelo se corrigiu sozinho, mas o dev tinha aprovado um diff que não era aplicável. Duas correções gerais:
- **Servidor:** status com a forma de justificativa (`Aguardando – …`) é recusado já no `dry_run`, com o exemplo certo (`status: "Aguardando", justification: "…"`). Vale para a `update` e a `add_action`.
- **Workflow:** o `ticket-to-dev` nomeava o destino só pela justificativa. Agora diz status e justificativa separados.

Também ficou explícito no `ticket-to-dev` quando o ok do rascunho basta para aplicar e quando o `dry_run` exige um ok novo.

**Haiku, depois das correções: 69/69** (3 rodadas de W1–W3, US$ 0,13). Nas três, a triagem saiu igual (`Recuperação de Backup`, `Demanda`, `Alta`, `3 - Infra`, status `Novo`), e a spec vaga não inventou requisito.

**Regressão M1–E3 (Haiku, 1 rodada): 40/41.** A falha foi no M2: a resposta está certa (os 3 do Protheus, com o 4777 excluído e o motivo), mas o filtro de serviço foi feito lendo os resultados, e não com `service_path`. A skill de conhecimento não mudou nesta fase; é a mesma variação que a rodada 2 corrigiu. Fica para as várias rodadas da Fase 8.

## Rodada 4 — Fase 8, 2026-12-02

Tarefas de ajuste e held-out no Haiku (2 rodadas) e held-out no Sonnet (1 rodada). O runner passou a medir também erros de tool, tokens e tempo, e a semear arquivos na pasta de trabalho (H7). Resultados e achados (F1: o `dry_run` aceita urgência inválida; F2: erro de schema sai cru) em [`evals/PHASE8.md`](../../../evals/PHASE8.md).
