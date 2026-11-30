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

TODO (Fase 10): adicionar o marketplace `rzcagent` e instalar o plugin.

## Configuração

| Opção (`userConfig`) | Variável no MCP server | Uso |
|---|---|---|
| `api_token` (sensível, guardado no cofre do SO) | `MOVIDESK_API_TOKEN` | Autentica na API. As ações aparecem em nome do dono do token |
| `agent_email` | `MOVIDESK_AGENT_EMAIL` | Filtro de chamados atribuídos a você |

## Comandos

TODO (Fase 5): exemplos de `/movidesk:triage-ticket` e `/movidesk:ticket-to-dev`.

## Evals

TODO (Fase 8): como rodar `claude plugin eval plugins/movidesk`. A baseline está em [`evals/BASELINE.md`](evals/BASELINE.md).

## Como contribuir

TODO (Fase 10). Antes de mudar conteúdo, leia [`DESIGN.md`](DESIGN.md) e use os termos do [`GLOSSARIO.md`](GLOSSARIO.md).
