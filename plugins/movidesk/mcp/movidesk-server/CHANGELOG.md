# Changelog — MCP server `movidesk`

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o pacote usa [versionamento semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

## [0.1.2] - 2026-12-04

### Fixed

- `update` e `add_action` recusam com `INVALID_INPUT`, já no `dry_run`, justificativa fora de `Aguardando` ou fora do formato `Aguardando – <motivo>`, e indicam pôr o motivo no texto da ação. Antes, o motivo de um cancelamento em texto livre passava no `dry_run` e a API recusava ao aplicar ("There is no match for the Reason value entered"). Justificativa vazia conta como ausente, e a descrição do campo diz que `Cancelado` e `Resolvido` vão sem justificativa.

## [0.1.1] - 2026-12-04

### Fixed

- `find_person_by_email` pedia `$expand=emails,teams`, e a API recusa (`teams` não é propriedade de navegação, V6). Quebrava a `movidesk_ticket_add_action` já no `dry_run`, a busca com `owner` e a troca de responsável. Agora `teams` vai no `$select`.

## [0.1.0] - 2026-12-02

### Added

- Tarefas held-out H1–H7 nas evals da IA (`--set heldout`) e métricas de erros de tool, tokens e tempo no runner (Fase 8).
- Tarefas W1–W3 nas evals da IA, com os workflows `/movidesk:triage-ticket` e `/movidesk:ticket-to-dev` (Fase 5).
- Tools `movidesk_ticket_get`, `movidesk_ticket_search`, `movidesk_ticket_update` e `movidesk_ticket_add_action`, conforme o [TOOLS.md](TOOLS.md) (Fase 4).
- `dry_run` padrão e `expected_last_update` obrigatório para aplicar escritas.
- Limite local de 10 requisições por minuto, sem retry automático.
- Leitura interna, em cache, de `/services` (caminho → id) e `/persons` (e-mail → agente).
- Testes unitários com HTTP mockado, smoke test via stdio e testes de integração pulados sem token.
- Scaffold do pacote `movidesk-server` (Fase 2).

### Fixed

- `update` e `search` recusam categoria e urgência fora das listas da conta com `INVALID_INPUT` e os valores válidos: o `dry_run` não mostra mais um diff que a API recusaria, e a busca não devolve zero chamados em silêncio (Fase 8, F1).
- Violações do schema da tool (tamanho, limites, valores de `Literal`) voltam como `INVALID_INPUT` acionável em português, em vez do texto cru do pydantic (Fase 8, F2).
- `[tool.uv] link-mode = "copy"`: o `.venv` de desenvolvimento não usa hard links, que o `claude plugin eval` recusa.
- `update` e `add_action` recusam no `dry_run` um status com a forma de justificativa (`Aguardando – …`), em vez de mostrar um diff que a API recusaria ao aplicar.
