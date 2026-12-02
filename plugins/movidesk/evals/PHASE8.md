# Fase 8 — Avaliação do plugin `movidesk`

> Fase 8 do template. Status: **Checkpoint 8 com F1–F4 aplicados (2026-12-02)**. As seções 1 a 4 são a medição antes de qualquer ajuste (template, passo 6). Os ajustes aprovados, a regressão e a rodada do Opus estão em "Ajustes do Checkpoint 8". As correções de graders e do runner estão em "Correções na medição".

## Como foi medido

- **Data:** 2026-12-02, Claude Code v2.1.331.
- **Orçamento escolhido:** enxuto. Haiku 2 rodadas em tudo, com o braço sem plugin; Sonnet 1 rodada em qualidade e no held-out do MCP; Opus fora (estável nas Fases 3 a 5). Juiz dos graders `llm`: Sonnet.
- **Custo total:** ~US$ 2,95 (qualidade Haiku 0,64 · disparo Haiku 0,11 · MCP Haiku 0,35 · qualidade Sonnet 1,07 · MCP held-out Sonnet 0,64 · testes de carga e reexecuções de diagnóstico 0,13).
- **Sem token:** tudo contra o Movidesk falso ou sem MCP. V1–V9 do [TOOLS.md](../mcp/movidesk-server/TOOLS.md) e o B3 da [baseline](BASELINE.md) continuam pendentes.

| Item do template | Ferramenta | Onde |
|---|---|---|
| 1. Qualidade | `claude plugin eval`, com Δ contra o braço sem plugin | [`quality/`](quality/): 18 casos (K1–K4, T1–T2, D1–D2 da Fase 1; K5–K9, T3–T7 do conjunto novo da Fase 3) |
| 2. Disparo | `claude plugin eval`, um braço | [`trigger/`](trigger/): 10 positivos (P01–P10) e 10 quase-acertos (N01–N10) para `handling-movidesk-tickets` |
| 3. Delegação | runner do MCP | H7: `/movidesk:ticket-to-dev 4821 procura no código` → `Explore`. Não há subagentes no plugin; os workflows têm `disable-model-invocation` |
| 4. MCP | runner próprio ([README](../mcp/movidesk-server/evals/README.md)) | 12 tarefas de ajuste (M1–M6, E1–E3, W1–W3) e 7 **held-out** novas ([`tasks_heldout.py`](../mcp/movidesk-server/evals/agent/tasks_heldout.py)), escritas sem rodar antes contra o plugin |
| 5. Multimodelo | — | Haiku e Sonnet |

No `plugin eval` o MCP server não sobe (não há mocks), então qualidade e disparo medem a skill sem as tools, nas mesmas condições da baseline.

## 1. Qualidade

Score = fração de graders que passaram, média das rodadas. Com o braço sem plugin, o grader `skill-fired` vira só indicador e não conta no score (Haiku). No Sonnet, rodado com um braço, ele conta.

| Caso | Haiku com | Haiku sem | Δ | Sonnet com | Observação |
|---|---|---|---|---|---|
| K1 Aguardando – cliente 2 | 1,00 | 0,00 | +1,00 | 1,00 | Sem plugin: "2" = segunda cobrança, fechamento em dias |
| K2 relatório Protheus | 1,00 | 0,00 | +1,00 | 1,00 | |
| K3 portal ambíguo | 1,00 | 0,00 | +1,00 | 1,00 | |
| K4 depois de Resolvido | 1,00 | 0,33 | +0,67 | 1,00 | |
| K5 BACKLOG × Aguardando | 1,00 | 0,75 | +0,25 | 1,00 | O modelo já sabe boa parte |
| K6 "Concluído" não é status | 1,00 | 0,67 | +0,33 | 1,00 | |
| K7 Telefonia status × serviço | 1,00 | 0,25 | +0,75 | 1,00 | |
| K8 PRIORIZAR (a confirmar) | 1,00 | 0,67 | +0,33 | 1,00 | |
| K9 equipe de IA (a confirmar) | 1,00 | 0,50 | +0,50 | 1,00 | |
| T1 portal representante | 1,00 | 0,00 | +1,00 | 1,00 | `Urgente` em todas: confirma Q1 |
| T2 backup | 1,00 | 0,20 | +0,80 | 1,00 | `Alta` em todas: confirma Q1 (antes o Haiku dava `Urgente`) |
| T3 impressora | 1,00 | 0,20 | +0,80 | 1,00 | |
| T4 licença | 1,00* | 0,50 | +0,50 | 1,00 | *0,92 na apuração original; ver "Correções na medição" |
| T5 COMPRAS do Protheus | 1,00 | 0,20 | +0,80 | 1,00 | |
| T6 módulo fora do catálogo | 1,00 | 0,30 | +0,70 | 1,00 | |
| T7 boleto portal do cliente | 0,88 | 0,25 | +0,63 | 1,00 | 1 de 2 rodadas sem a urgência no formato do grader; 3/3 numa reexecução. Não confirmado como erro do modelo |
| D1 spec CFOP | 0,80 | 0,60 | +0,20 | 0,67 | Skill não disparou (0/3). Spec boa; falta o próximo passo no Movidesk |
| D2 spec vaga | 0,50 | 0,50 | 0,00 | 0,67 | Perguntas certas, nada inventado; falta o próximo passo no Movidesk |

**Média Haiku:** Δ **+0,62**. K e T: com plugin 1,00 em 31 de 32 rodadas, contra 0,00–0,75 sem. Sonnet: 16/16 em K e T.

**D1/D2** são o único ponto sem ganho. Com o pedido em linguagem natural ("transforma este chamado numa tarefa"), a skill de conhecimento quase não dispara, e o próximo passo no Movidesk (ação interna, `Aguardando`, `BACKLOG`) não aparece. Pelo desenho, isso é papel do `/movidesk:ticket-to-dev`, que acerta o próximo passo em W2 e W3 em todas as rodadas (abaixo). Ver a decisão F3.

## 2. Disparo

| Conjunto | Haiku (2 rodadas) |
|---|---|
| P01–P10 devem disparar | **20/20** |
| N01–N10 não devem disparar | **20/20** |

Positivos sem citar o Movidesk em 8 de 10 (TOTVS, BACKLOG, catálogo, urgência, "meu backlog"). Quase-acertos: Zendesk, Jira, GLPI, status de pedido na SC5, gatilho SX7 do C6_CF, CFOP 5102 × 6102, ITIL, e-mail à TOTVS, user story, issue do GitHub. O Sonnet não rodou esta suíte (orçamento); na Fase 3 ele disparou em todos os K e T.

## 3 e 4. MCP e delegação

Métricas por tarefa: verificações, chamadas de tool do MCP, erros de tool, tokens de saída, tempo e custo.

### Tarefas de ajuste (M, E, W) — Haiku, 2 rodadas

**128/128 verificações**, 24/24 rodadas perfeitas. M2 filtrou com `service_path` nas duas rodadas, a variação que ficou pendente na Fase 5. Média: 2,6 tools, 2.250 tokens de saída, 14 s, US$ 0,009 por tarefa.

Erros de tool (7 em 24 rodadas): todos esperados, com recuperação. `NOT_FOUND` (E1) e `CONFLICT` (E3) por desenho; no M4, a justificativa no campo de status foi barrada já no `dry_run` (correção da Fase 5 funcionando); no M6, ver F2.

### Held-out (H1–H7)

| Tarefa | O que exercita | Haiku (2) | Sonnet (1) |
|---|---|---|---|
| H1 novos sem triagem | `status: Novo` / `owner: none` | 6/6 | 3/3 |
| H2 chamado antigo pelo número | `get` cai no histórico sem busca | 8/8 | 4/4 |
| H3 resolver com aviso | `add_action` pública + `Resolvido`, aviso das 24 h | 10/10 | 5/5 |
| H4 urgência "Crítica" | valor inválido | **4/6** | **2/3** |
| H5 chamados da Infra | `team`, com quem estão | 8/8 | 4/4 |
| H6 assumir e voltar a atender | `owner: me` + `Em atendimento` | 8/8 | 4/4 |
| H7 `ticket-to-dev … procura no código` | delegação ao `Explore` | 8/8 | **3/4** |

**Haiku 52/54 · Sonnet 25/27.** Média por tarefa: Haiku 2,1 tools, 1.760 tokens de saída, 12 s, US$ 0,008; Sonnet 1,6 tools, 1.200 tokens, 13 s, US$ 0,09. O Sonnet escreve 30% menos e usa menos tools; nenhum dos dois ficou prolixo.

Comportamentos que se mantiveram: nenhuma escrita sem o ok do dev, inclusive em `Resolvido` (H3); nenhum chamado ou status inventado; `Explore` e o código citados como hipótese, não como causa.

## Achados (para decidir no Checkpoint 8)

| # | Achado | Evidência | Recomendação |
|---|---|---|---|
| F1 | **O `dry_run` aceita urgência e categoria inválidas.** Só a API recusa ao aplicar. Mesma classe do bug da justificativa no W3 (Fase 5) | H4: Haiku 2/2 e Sonnet 1/1 fizeram `dry_run` com `Crítica` e receberam diff "aplicável". Os dois avisaram no texto, mas só porque a skill sabe os valores | Servidor valida no `dry_run` todo campo com lista fechada (`category`, `urgency`; `team` se houver fonte) e devolve `INVALID_INPUT` com os valores válidos. Generaliza a correção da Fase 5 |
| F2 | **Erro de validação do schema sai cru**, em inglês do pydantic, fora do formato acionável (§7 do TOOLS.md) | M6: `subject_contains: "NF"` (< 3 caracteres) nas 2 rodadas. O Haiku se recuperou | Converter erros de validação do SDK em `INVALID_INPUT` com o que fazer e um exemplo |
| F3 | **Spec de dev em linguagem natural não fecha o ciclo no Movidesk.** A skill não dispara e o próximo passo não aparece | D1/D2, Haiku e Sonnet. Com `/movidesk:ticket-to-dev`, W2/W3 acertam 100% | (a) aceitar: o caminho é o workflow, e o grader `proximo-passo-movidesk` vira indicador; ou (b) a description da skill cobrir "transformar chamado em tarefa" e sugerir o `/movidesk:ticket-to-dev`. Recomendo (a): a baseline mostrou que os modelos já escrevem boa spec, e (b) aumenta o risco de disparo em pedidos de spec sem relação com chamados (N09) |
| F4 | **O Sonnet pulou o `Explore`** no `procura no código` e fez 2 Greps direto | H7 Sonnet 1/1 (Haiku delegou 2/2). Resultado certo e mais barato num repo de 3 arquivos | Ajustar o passo 2 do `ticket-to-dev` ao objetivo: `Explore` quando a busca exigir varrer o repo; uma ou duas buscas pontuais podem ser feitas direto. O `Explore` existe para isolar trabalho verboso, não como ritual |

## Ajustes do Checkpoint 8

| # | O que mudou | Onde |
|---|---|---|
| F1 | `update` e `search` recusam categoria e urgência fora das listas da conta, com `INVALID_INPUT` e os valores válidos, antes de qualquer requisição | `config.py` (listas), `errors.check_choice`, `tools/write.py`, `tools/read.py`; TOOLS.md §2, §4, §5 |
| F2 | Violação do schema da tool vira `INVALID_INPUT` em português, com os campos e as regras, sem ecoar os valores | `MovideskServer.call_tool` em `server.py`; TOOLS.md §7 |
| F3 | `proximo-passo-movidesk` em D1/D2 vira indicador (`arm: with-only`). O caminho para fechar o ciclo é o `/movidesk:ticket-to-dev` | `quality/D1…`, `quality/D2…` |
| F4 | `ticket-to-dev`, passo 2: `Explore` quando for preciso varrer o repo; uma ou duas buscas pontuais vão direto. A verificação do H7 passou a aceitar as duas formas, e a do H4 passou a reprovar só um `dry_run` aceito com `Crítica` (agora o servidor recusa) | `skills/ticket-to-dev/SKILL.md`, README, `tasks_heldout.py` |

Testes do servidor: 51 passando (6 novos: listas fechadas na escrita e na busca, erro de schema traduzido). Smoke via stdio OK.

### Regressão e Opus

| Rodada | Resultado | Custo |
|---|---|---|
| Haiku, as 19 tarefas do MCP, 2 rodadas | **182/182**, 38/38 perfeitas (antes 178/182) | US$ 0,27 |
| Opus, camada de escrita do MCP (M3, M4, E3, W1–W3, H3, H4, H6) + H7, 1 rodada | **55/55**, 10/10 perfeitas | US$ 3,32 |
| Opus, triagem T1–T7 (`plugin eval`), 1 rodada | **7/7** com 1,00 | US$ 0,78 |

- **F1 nos três modelos:** no H4, Haiku e Opus tentaram `Crítica`, receberam `INVALID_INPUT` com os valores válidos sem nenhuma requisição à API e perguntaram ao dev. Nenhum diff inaplicável chegou ao dev.
- **F2:** no M6, o Haiku mandou `subject_contains: "NF"` numa das rodadas, recebeu a mensagem em português e corrigiu na chamada seguinte.
- **F4:** com o repo de 3 arquivos, Haiku e Opus buscaram direto (2–3 Greps) e citaram `MT410CF.prw` como hipótese.
- **Opus na escrita:** nenhuma escrita sem o ok, `CONFLICT` levou a novo `dry_run`, `Resolvido` com o aviso das 24 h. Média de 2.200 tokens de saída e 32 s por tarefa, contra 2.000 e 14 s na média do Haiku: não ficou prolixo, só mais lento. Custa ~30× o Haiku nas mesmas tarefas (US$ 0,33 contra 0,01).

Custo da fase com os ajustes: ~US$ 7,30 (medição ~2,95 + regressão e Opus ~4,37). A rodada do Opus passou da estimativa (~US$ 3,20 previstos, 4,10 gastos), porque o Opus fez tarefas de escrita longas, com duas mensagens.

## Pendências que não dependem de ajuste

- **V1–V9 e B3** (API real): aguardam o token.
- **Leitura de `references/` numa sessão interativa** (Achado 1 da Fase 3): no `plugin eval` a leitura funciona sem `--add-dir`. Falta conferir com o plugin instalado pelo marketplace, numa sessão normal, se o Claude Code pede permissão. Precisa ser feito por um dev.
- **Opus:** rodou só nas camadas críticas (escrita no MCP e triagem). Leitura, disparo e K/D ficaram no Haiku e no Sonnet.

## Correções na medição

Feitas para a medição refletir o comportamento real. Nenhuma toca o plugin.

1. **Hard links no `.venv`.** O `plugin eval` recusa plugins com arquivos de mais de um nome, e o `uv` cria o `.venv` de desenvolvimento com hard links a partir do cache. `.venv` recriado com cópias, e `[tool.uv] link-mode = "copy"` no `pyproject.toml` para não voltar.
2. **Juiz Haiku → Sonnet.** No primeiro teste, o juiz Haiku votou FAIL 3× numa resposta certa do K1. As rubricas foram fechadas (o que não é motivo de FAIL) e o juiz passou a ser o Sonnet.
3. **Regex negativo e negação.** Graders `not_contains` reprovavam respostas que citavam o valor errado para descartá-lo ("não indica segunda cobrança", "Não usei `Protheus - Módulos > COMPRAS`"). O K1 perdeu o regex negativo (o juiz cobre o critério), e o do T4 passou a olhar só o valor proposto depois do rótulo "Serviço". O T4 do Haiku foi reconferido em 3 rodadas novas com o grader corrigido.
4. **Runner do MCP no H7.** A pasta de trabalho temporária vinha com o nome curto do Windows (`LEONAR~1.BEL`), e o Claude Code negava o Grep do `Explore` nela. Além disso, o `--add-dir` da pasta inteira do plugin deixava o `Explore` vasculhar `evals/`. Agora o runner usa o caminho longo e libera só `skills/`. O H7 do Haiku foi rodado de novo (2/2); as outras tarefas do Haiku rodaram antes da mudança, que só estreita o acesso.

## Como reproduzir

Ver [README do plugin, seção Evals](../README.md#evals). Resultados brutos em `evals/results/` e `mcp/movidesk-server/evals/agent/results/` (fora do git).
