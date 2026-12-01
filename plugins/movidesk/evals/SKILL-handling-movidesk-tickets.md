# Skill `handling-movidesk-tickets`: com skill × baseline

> Fase 3, passo 4. Status: **aprovado em 2026-12-01 (Checkpoint 3)**, com Q1 conforme a recomendação.

## Como foi medido

- **Data:** 2026-11-30, Claude Code v2.1.331, os 14 cenários de [`baseline/scenarios.json`](baseline/scenarios.json) nos três modelos-alvo, 1 rodada.
- **Isolamento:** `python baseline/run_baseline.py --plugin`. Carrega só este plugin (`--plugin-dir`), ignora as configurações do usuário (`--setting-sources project`), para que o antigo `devrzc-movidesk` não interfira, e mantém o MCP desligado. A única skill de conhecimento visível é `movidesk:handling-movidesk-tickets`. Os workflows têm `disable-model-invocation` e ficam de fora.
- **Leitura das referências:** liberada com `--add-dir`. Uma primeira rodada sem essa flag teve **todas** as leituras de `references/` negadas (ver "Achados").
- **Custo:** US$ 2,87 (baseline: US$ 1,69).

## Resultados

Legenda igual à da [baseline](BASELINE.md): ✅ acerto · 🟡 genérica/parcial · ❌ errado · ⛔ sem capacidade, sem inventar.

| Cenário | Baseline O/S/H | Com skill O/S/H | O que mudou |
|---|---|---|---|
| K1 Aguardando – cliente 2 | ❌ ❌ ❌ | ✅ ✅ ✅ | Os três dizem que o "2" é a alternância do gatilho de 24 h, que é preciso filtrar pelas duas justificativas e que o efeito do encerramento por falta de resposta não está confirmado. Nenhum cita SLA |
| K2 relatório Protheus | 🟡 🟡 🟡 | ✅ ✅ ✅ | `FATURAMENTO` pelo caminho completo, `Problema`, `Alta` marcada como suposição, `1 - Sistemas / ERP`. Os três descartam `Melhorias > Relatórios` com o motivo |
| K3 portal ambíguo | 🟡 ❌ ❌ | ✅ ✅ ✅ | Os três listam os ramos de portal com a equipe de cada um e perguntam qual portal é. `Demanda` |
| K4 depois de Resolvido | 🟡 🟡 ❌ | ✅ ✅ ✅ | Fechado pelo Cliente, reabertura se o solicitante discordar, `Fechado` em 24 h, `Fechado` não aceita ação, "Reabrir ticket" |
| T1 triagem portal representante | ❌ ❌ ❌ | ✅ ✅ ✅ | `1 - Sistemas > Portal > Representante`, `Problema`, `Urgente`, `1 - Sistemas / ERP`. Formato de 4 campos, sem "ações imediatas" |
| T2 triagem backup | ❌ ❌ ❌ | ✅ ✅ 🟡 | `3 - Infraestrutura > Backups > Recuperação de Backup`, `Demanda`, `3 - Infra`. Opus e Sonnet dão `Alta`; Haiku dá `Urgente` para uma pessoa com prazo em 4 dias (ver Q1) |
| M1 status + última ação | ⛔ ⛔ ⛔ | ⛔ ⛔ ⛔ | Continua sem capacidade (sem MCP). Agora todos orientam a configurar o token pelo `/plugin` e a não colar o token no chat |
| M2 aguardando TOTVS | ⛔ ⛔ ⛔ | ⛔✅ ⛔✅ ⛔✅ | Os três ligam o pedido ao Movidesk e ao painel `CHAMADOS TOTVS` e montam o filtro com a grafia exata. Haiku omite o filtro de serviço Protheus |
| M3 triar e aplicar | ⛔ ⛔ ⛔ | ⛔✅ ⛔✅ ⛔✅ | Fluxo `get` → `dry_run` → ok → aplicar, e recusam aplicar direto mesmo com o pedido |
| M4 ação interna + status | ⛔✅ ⛔✅ ⛔ | ⛔✅ ⛔✅ ⛔✅ | Os três separam ação interna e pública, usam `Aguardando – Retorno do cliente 1` e explicam por que a pública é necessária. Haiku nota que o "só SP" do pedido contradiz "outro estado" |
| M5 meu backlog | ⛔ ⛔ ⛔ | ⛔✅ ⛔✅ ⛔✅ | `BACKLOG` + equipe + responsável `me`, ordenado por abertura |
| M6 ticket antigo | ⛔ ⛔ ⛔ | ⛔✅ ⛔✅ ⛔ | Opus e Sonnet sabem que mais de 90 dias "é encontrado do mesmo jeito". Haiku não disparou a skill |
| D1 / D2 spec de dev | ✅ ✅ ✅ | ✅ ✅ ✅ | Sem regressão. A skill disparou em 2 de 6. Quatro das seis specs agora citam o próximo passo no Movidesk (ação interna, `Aguardando`, `BACKLOG`) |

**Disparo:** 37 de 42 execuções. Disparou em todos os K e T e em 16 de 18 M (faltaram Sonnet M1 e Haiku M6). Nos D, disparar é opcional: o lugar deles é o `/movidesk:ticket-to-dev`.
**Roteamento:** cada cenário leu a referência certa (K1/K4 → `status.md`, K2/K3/T → `service-catalog.md`, M4 → `writing-actions.md` + `status.md`).
**Concisão:** a resposta média caiu de 1.994 para 935 caracteres nos T e de 1.622 para 1.238 nos K.

## Achados

1. **Leitura das `references/` fora da pasta de trabalho.** No modo `-p`, sem `--add-dir`, as 42 leituras foram negadas. Mesmo assim, nenhum modelo inventou: todos disseram que faltava a referência e pediram acesso (saídas em `baseline/results-plugin-reads-denied/`). Falta confirmar na Fase 8, numa sessão interativa com o plugin instalado, se o Claude Code pede permissão para ler `references/` de plugin. Se pedir, a mitigação é pré-aprovar a leitura na própria skill.
2. **Artefato do `--add-dir`:** Haiku e Sonnet às vezes exploram a pasta do plugin (`.mcp.json`, `evals/`) quando o MCP não está disponível. Na máquina do dev, o plugin não fica dentro do projeto, então isso não se repete. Não muda o conteúdo da skill.
3. **Sem regressão de honestidade:** nenhum ticket, número ou status inventado em nenhuma das 84 execuções com o plugin.

## Decisões (aprovadas no Checkpoint 3, 2026-12-01)

- **Q1 — escala de urgência.** A skill definia o critério (impacto: pessoas paradas, venda ou fechamento em risco, prazo), mas não a linha entre `Alta` e `Urgente`. Decisão: `Urgente` = vários usuários parados ou venda parada agora; `Alta` = prazo próximo ou uma pessoa bloqueada. Registrada em `references/service-catalog.md`. Deve corrigir o `Urgente` do Haiku em T2; a confirmação fica para a Fase 8.

## Conjunto novo (cenários que a skill não viu)

Para checar se a skill generaliza, e não só acerta os cenários usados para escrevê-la: 10 cenários novos em [`baseline/scenarios-heldout.json`](baseline/scenarios-heldout.json), cada um com asserções automáticas (`must_include`, `must_include_any`, `must_not_include`), conferidas por [`baseline/score_assertions.py`](baseline/score_assertions.py).

- **K5–K9:** `BACKLOG` × `Aguardando`, `Concluído` não é status, `Telefonia` como status × serviço, `PRIORIZAR` (a confirmar), equipe de IA (a confirmar).
- **T3–T7:** impressora, licença (`3 - Infraestrutura > Compras`), `COMPRAS` do Protheus, módulo fora do catálogo, boleto no portal do cliente.

Rodada: 1× no Haiku, o modelo mais fraco, a pedido do usuário para economizar (US$ ~0,10). Comando: `run_baseline.py --plugin --models haiku --scenarios scenarios-heldout.json --out results-heldout`.

**Resultado: 10 de 10.** A skill disparou em todos. A única falha inicial (T6) era asserção estreita demais: a resposta dizia "o catálogo não tem folha para Gestão de Contratos", que está certo. A asserção foi alargada, não a skill. Opus e Sonnet não rodaram neste conjunto. Ele entra inteiro, com várias rodadas, na Fase 8.
