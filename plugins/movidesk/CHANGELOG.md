# Changelog

Todas as mudanças relevantes do plugin `movidesk` ficam neste arquivo.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o plugin usa [versionamento semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.1.2] - 2026-12-04

### Added

- Hook `PreToolUse` (`hooks/guard_plugin_files.py`) que bloqueia editar os arquivos instalados dos plugins rzagent (cache e clone do marketplace), por Edit/Write/NotebookEdit ou por comando Bash/PowerShell que cite esses caminhos. Quando uma tool dava erro, o Claude de quem usa o plugin editava o servidor instalado e pedia `/reload-plugins`; agora ele recebe a orientação de relatar o erro e avisar o mantenedor. Ler pela tool Read continua livre.

### Fixed

- Cancelar com o motivo no campo `justification` ("Todos os chamados tratam do mesmo assunto.") passava no `dry_run` e a API recusava ao aplicar com "There is no match for the Reason value entered". Agora `movidesk_ticket_update` e `movidesk_ticket_add_action` recusam já no `dry_run` justificativa fora de `Aguardando` ou fora do formato `Aguardando – <motivo>`, e indicam pôr o motivo no texto da ação. Justificativa vazia conta como ausente. A referência `status.md` e a descrição do campo dizem que `Cancelado` e `Resolvido` vão sem justificativa (os cancelados da conta têm todos justificativa vazia).

## [0.1.1] - 2026-12-04

### Added

- CI no GitHub Actions, sem gastar token: validação do marketplace e do plugin, versões iguais em todos os arquivos (`scripts/check_versions.py`), entrada no CHANGELOG (`scripts/check_changelog.py`), gitleaks, e `ruff`, `pytest` e o smoke do servidor no Python 3.10.
- Workflows manuais: `Evals` (Haiku, 1 rodada, sem o braço "sem plugin", com teto de custo, pagos pela `ANTHROPIC_API_KEY`) e `Release` (confere as versões, cria a tag e publica o GitHub Release com as notas do CHANGELOG).
- `ruff` no grupo `dev` do servidor, com as correções que ele apontou.

### Changed

- `smoke_stdio.py` sai com código 1 se a chamada não voltar como erro `TOKEN_MISSING`, e `run_agent_evals.py` sai com 1 se alguma verificação falhar. Antes, os dois sempre saíam com 0, e o CI não perceberia uma falha.
- README: "Como contribuir" mostra o que o CI confere e como rodar as evals e o release pelo GitHub.

### Fixed

- Busca de pessoa por e-mail (`/persons`) pedia `$expand=emails,teams`, e a API recusa com `API_REJECTED`, porque `teams` não é propriedade de navegação (V6). Com isso falhavam a `movidesk_ticket_add_action` (já no `dry_run`, ao resolver o autor), a busca com `owner` e a troca de responsável na `movidesk_ticket_update`. Agora `teams` vai no `$select`. O mock de `/persons` nos testes recusa `$expand=teams` como a API.

## [0.1.0] - 2026-12-02

Primeira versão: MCP server `movidesk`, skill de conhecimento `handling-movidesk-tickets` e os workflows `/movidesk:triage-ticket` e `/movidesk:ticket-to-dev`, publicados no marketplace `rzagent`.

### Added

- README com instalação pelo marketplace, a regra de permissão que libera a leitura das `references/` da skill de conhecimento, o aviso sobre plugins antigos de Movidesk e o guia de contribuição e release (Fase 10).
- Evals da Fase 8 no formato do `claude plugin eval`: `evals/quality/` (18 casos, com Δ contra o braço sem plugin) e `evals/trigger/` (20 queries de disparo da skill). Tarefas held-out H1–H7 no runner do MCP, que agora mede também erros de tool, tokens e tempo. Resultados em `evals/PHASE8.md`.
- Workflows `/movidesk:triage-ticket` e `/movidesk:ticket-to-dev` (Fase 5): passos numerados, checklist, loop de validação, `dry_run` → ok → aplicar e templates em `assets/`. Leitura do chamado pré-aprovada (`allowed-tools`); escritas continuam pedindo permissão.
- Skill de conhecimento `handling-movidesk-tickets` (Fase 3): status e justificativas da ROZAC, catálogo de serviços, ações interna × pública e uso das tools `movidesk_ticket_*`, cortada às lacunas da baseline. Comparação com a baseline em `evals/SKILL-handling-movidesk-tickets.md`.
- `run_baseline.py --plugin` e `--scenarios`; conjunto novo de 10 cenários com asserções (`scenarios-heldout.json`, `score_assertions.py`).
- Ícone do plugin (`.claude-plugin/icon.png`, 512 px), gerado a partir de `assets/brand/rzagent-app-icon.svg`.
- Scaffold do plugin (Fase 2): manifesto com `userConfig` e `network.hosts`, registro do MCP server `movidesk`, skills `handling-movidesk-tickets`, `triage-ticket` e `ticket-to-dev` como esqueleto.
- Baseline sem artefatos em `evals/BASELINE.md` (Fase 1).
- Arquitetura de artefatos em `DESIGN.md` (Fase 0).

### Changed

- Validação final (Fase 9): os workflows leem o catálogo e as regras de ação direto da skill de conhecimento (`${CLAUDE_PLUGIN_ROOT}`), sem repetir critérios nem checklist, e pré-aprovam essa leitura. A regra de texto puro das ações foi para `writing-actions.md`. O checklist da classificação no catálogo ganhou "nenhum campo fora dos quatro" e "módulo fora do catálogo". Data removida da linha `Urgente` × `Alta`. Saída do `dry_run` sem o termo "Prévia". GLOSSARIO: "time" (pessoas envolvidas) e "classificar" aceitos pelo contexto. Registro em `evals/PHASE9.md`.
