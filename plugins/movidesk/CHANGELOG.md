# Changelog

Todas as mudanças relevantes do plugin `movidesk` ficam neste arquivo.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o plugin usa [versionamento semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added

- Evals da Fase 8 no formato do `claude plugin eval`: `evals/quality/` (18 casos, com Δ contra o braço sem plugin) e `evals/trigger/` (20 queries de disparo da skill). Tarefas held-out H1–H7 no runner do MCP, que agora mede também erros de tool, tokens e tempo. Resultados em `evals/PHASE8.md`.
- Workflows `/movidesk:triage-ticket` e `/movidesk:ticket-to-dev` (Fase 5): passos numerados, checklist, loop de validação, `dry_run` → ok → aplicar e templates em `assets/`. Leitura do chamado pré-aprovada (`allowed-tools`); escritas continuam pedindo permissão.
- Skill de conhecimento `handling-movidesk-tickets` (Fase 3): status e justificativas da ROZAC, catálogo de serviços, ações interna × pública e uso das tools `movidesk_ticket_*`, cortada às lacunas da baseline. Comparação com a baseline em `evals/SKILL-handling-movidesk-tickets.md`.
- `run_baseline.py --plugin` e `--scenarios`; conjunto novo de 10 cenários com asserções (`scenarios-heldout.json`, `score_assertions.py`).
- Ícone do plugin (`.claude-plugin/icon.png`, 512 px), gerado a partir de `assets/brand/rzagent-app-icon.svg`.
- Scaffold do plugin (Fase 2): manifesto com `userConfig` e `network.hosts`, registro do MCP server `movidesk`, skills `handling-movidesk-tickets`, `triage-ticket` e `ticket-to-dev` como esqueleto.
- Baseline sem artefatos em `evals/BASELINE.md` (Fase 1).
- Arquitetura de artefatos em `DESIGN.md` (Fase 0).
