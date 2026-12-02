# Plugin `movidesk`

Consulta, tria e atualiza chamados do Movidesk da TI da ROZAC sem sair do Claude Code, e transforma chamados em trabalho de desenvolvimento.

> Versão 0.1.0, em construção. As seções marcadas com TODO são preenchidas nas fases seguintes do `TEMPLATE-plano-artefatos-agentes.md`.

## Artefatos incluídos

| Tipo | Nome | Papel |
|---|---|---|
| MCP server | `movidesk` | Dá a capacidade: ler, buscar e atualizar chamados pela API do Movidesk |
| Skill de conhecimento | `handling-movidesk-tickets` | Ensina o processo da ROZAC (status, catálogo, triagem) e o uso das tools |
| Skill de workflow | `/movidesk:triage-ticket <número>` | Propõe a triagem de um chamado e aplica depois do seu ok |
| Skill de workflow | `/movidesk:ticket-to-dev <número>` | Converte um chamado numa especificação de dev |

## Pré-requisitos

- Claude Code ≥ 2.1.328
- [`uv`](https://docs.astral.sh/uv/) instalado (resolve Python e dependências do MCP server)
- Token pessoal da API do Movidesk

## Instalação

TODO (Fase 10): adicionar o marketplace `rzagent` e instalar o plugin.

## Configuração

| Opção (`userConfig`) | Variável no MCP server | Uso |
|---|---|---|
| `api_token` (sensível, guardado no cofre do SO) | `MOVIDESK_API_TOKEN` | Autentica na API. As ações aparecem em nome do dono do token |
| `agent_email` | `MOVIDESK_AGENT_EMAIL` | Filtro de chamados atribuídos a você |

## Comandos

Os dois workflows leem o chamado pelo MCP, mostram o que vai mudar no Movidesk (`dry_run`) e só gravam depois do seu ok. Gravar sempre pede permissão ao Claude Code; ler, não.

### `/movidesk:triage-ticket <número> [observação]`

Propõe Serviço (caminho completo do catálogo), Categoria, Urgência e equipe, com uma linha de justificativa cada, e aplica depois do ok. O status não muda: o chamado triado continua em `Novo`, no painel da área, até o time decidir entre `BACKLOG` e `Em atendimento`. O agente fica vazio, a menos que você peça.

```
/movidesk:triage-ticket 4830
/movidesk:triage-ticket 4830 e atribui a mim
```

Quando o texto deixa dúvida (qual dos portais, módulo fora do catálogo), o workflow pergunta antes de propor o `dry_run`.

### `/movidesk:ticket-to-dev <número> [observação]`

Transforma o chamado numa especificação de dev com formato fixo (contexto, reprodução, esperado × atual, sistema afetado, hipóteses, critérios de aceite, dúvidas) e propõe o próximo passo no chamado:

| Situação | Próximo passo proposto |
|---|---|
| Spec completa, o time vai trabalhar agora | Ação interna com o resumo; `Em atendimento` |
| Falta informação do solicitante | Ação pública com as perguntas; `Aguardando` + `Aguardando – Retorno do cliente 1` |
| Spec completa, mas fica para depois | Ação interna com o resumo; `BACKLOG` |

```
/movidesk:ticket-to-dev 4821
/movidesk:ticket-to-dev 4821 procura no código
```

Com "procura no código", o workflow busca no repositório atual (com o subagente `Explore` quando precisa varrer o repo; uma busca pontual vai direto) e cita os arquivos como hipótese. A spec fica no chat; para salvar num arquivo, peça e diga onde.

Sem token configurado, os dois workflows aceitam o texto do chamado colado na conversa, mas não gravam nada.

## Evals

Duas ferramentas, cada uma no que mede melhor. Resultados da Fase 8 em [`evals/PHASE8.md`](evals/PHASE8.md); baseline sem plugin em [`evals/BASELINE.md`](evals/BASELINE.md).

| Suíte | Onde | O que mede |
|---|---|---|
| Qualidade | `evals/quality/` (`claude plugin eval`) | Triagem, status e specs com o plugin × sem plugin (Δ). Graders `regex` nos valores exatos do catálogo, `llm` só onde o critério é semântico |
| Disparo | `evals/trigger/` (`claude plugin eval`) | 10 pedidos que devem disparar `handling-movidesk-tickets` e 10 quase-acertos que não devem |
| MCP | `mcp/movidesk-server/evals/` (runner próprio) | Tarefas multi-passo com o servidor real contra um Movidesk falso: verifica as requisições que chegam à API, não só o texto. Ver o [README](mcp/movidesk-server/evals/README.md) |

```bash
cd plugins/movidesk
# qualidade, com o braço sem plugin (Δ); juiz Sonnet porque o Haiku reprova respostas certas
claude plugin eval . --tag quality --runs 2 --model claude-haiku-5-5 --judge-model sonnet --max-cost-usd 2
# disparo: um braço só (sem plugin a skill nunca dispara)
claude plugin eval . --tag trigger --runs 2 --ablation none --model claude-haiku-5-5
# MCP: tarefas de ajuste (main), held-out ou todas
cd mcp/movidesk-server && uv run python evals/agent/run_agent_evals.py --model haiku --set all --runs 2
```

O MCP server não sobe no `claude plugin eval` (não há mocks): as suítes de qualidade e disparo medem a skill sem as tools, como a baseline. O `.venv` de desenvolvimento usa cópias em vez de hard links (`[tool.uv] link-mode = "copy"`), porque o `plugin eval` recusa plugins com arquivos de mais de um nome.

## Como contribuir

TODO (Fase 10). Antes de mudar conteúdo, leia [`DESIGN.md`](DESIGN.md) e use os termos do [`GLOSSARIO.md`](GLOSSARIO.md).
