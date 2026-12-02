# Plugin `movidesk`

Consulta, tria e atualiza chamados do Movidesk da TI da ROZAC sem sair do Claude Code, e transforma chamados em trabalho de desenvolvimento.

Versão 0.1.0. Mudanças no [CHANGELOG](CHANGELOG.md).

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
- Acesso de leitura ao repositório [`devrozac/rzagent`](https://github.com/devrozac/rzagent) no GitHub

## Instalação

No Claude Code:

```
/plugin install movidesk --marketplace devrozac/rzagent
```

Ou pelo terminal, em dois passos:

```bash
claude plugin marketplace add devrozac/rzagent
claude plugin install movidesk@rzagent
```

Depois, preencha o token e o e-mail em `/plugin configure movidesk@rzagent` (ver [Configuração](#configuração)). O MCP server sobe sozinho na primeira sessão: o `uv` cria o ambiente Python na pasta de dados do plugin, e por isso a primeira chamada demora alguns segundos a mais.

Para atualizar: `claude plugin update movidesk@rzagent` e reinicie o Claude Code.

### Liberar a leitura das referências

A skill `handling-movidesk-tickets` guarda o catálogo de serviços, os status e as regras de ação em `references/`, e lê esses arquivos quando precisa. O plugin instalado fica fora do projeto, então o Claude Code pede permissão a cada leitura; recusada, a skill não responde em vez de chutar um serviço. Os workflows já trazem essa permissão; a skill de conhecimento não pode trazer, porque isso faria o próprio carregamento dela pedir permissão.

Para não aprovar a leitura a cada vez, adicione esta regra em `~/.claude/settings.json`:

```json
{
  "permissions": {
    "allow": ["Read(~/.claude/plugins/cache/rzagent/movidesk/**)"]
  }
}
```

A regra só libera **leitura** dos arquivos do plugin. Ela vale para qualquer versão; as escritas no Movidesk continuam pedindo permissão.

### Plugins antigos de Movidesk

Se você usou o `devrzc-movidesk` (marketplace `devrzc-plugins`) ou outra skill de Movidesk, desative antes: nos testes, a skill antiga disparou no lugar da `handling-movidesk-tickets` e chegou a ser carregada junto com ela, com regras diferentes.

```bash
claude plugin list                       # veja o que está instalado
claude plugin uninstall devrzc-movidesk@devrzc-plugins
```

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

Duas ferramentas, cada uma no que mede melhor. Resultados da Fase 8 em [`evals/PHASE8.md`](evals/PHASE8.md), a regressão da Fase 9 em [`evals/PHASE9.md`](evals/PHASE9.md) e o teste de instalação em [`evals/PHASE10.md`](evals/PHASE10.md); baseline sem plugin em [`evals/BASELINE.md`](evals/BASELINE.md).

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

Antes de mudar conteúdo, leia o [`DESIGN.md`](DESIGN.md) (o porquê de cada artefato e as decisões D1–D8) e use os termos do [`GLOSSARIO.md`](GLOSSARIO.md).

| Para mudar | Onde |
|---|---|
| Processo da ROZAC: status, catálogo, regras de ação | `skills/handling-movidesk-tickets/` (o `SKILL.md` e as `references/`). Os workflows leem daqui; não repita critérios neles |
| Passos de um workflow, ou o formato da proposta e da spec | `skills/triage-ticket/` ou `skills/ticket-to-dev/`, com o template em `assets/` |
| Tools, chamadas à API, erros | `mcp/movidesk-server/`, com o contrato no [`TOOLS.md`](mcp/movidesk-server/TOOLS.md) |

Para testar sem instalar, carregue o plugin direto da pasta:

```bash
claude --plugin-dir plugins/movidesk
```

Antes de abrir o PR:

1. `uv run pytest` em `mcp/movidesk-server/`, se mexeu no servidor.
2. As suítes de [Evals](#evals) que cobrem o que você mudou, comparando com o [`PHASE8.md`](evals/PHASE8.md).
3. `claude plugin validate plugins/movidesk --strict` e `claude plugin validate .` na raiz do repositório.
4. Uma entrada no [`CHANGELOG.md`](CHANGELOG.md), em `[Unreleased]`.

**Release:** suba a versão (semver) no `plugin.json`, na entrada do `.claude-plugin/marketplace.json` da raiz, no `metadata.version` das 3 skills e, se o servidor mudou, no `pyproject.toml` e no `__init__.py` dele. Mova o `[Unreleased]` do CHANGELOG para a versão nova e crie a tag com `claude plugin tag plugins/movidesk`, que confere se o manifesto e o marketplace concordam.
