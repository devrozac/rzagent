# Changelog — MCP server `movidesk`

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o pacote usa [versionamento semântico](https://semver.org/lang/pt-BR/).

## [Unreleased]

### Added

- Tools `movidesk_ticket_get`, `movidesk_ticket_search`, `movidesk_ticket_update` e `movidesk_ticket_add_action`, conforme o [TOOLS.md](TOOLS.md) (Fase 4).
- `dry_run` padrão e `expected_last_update` obrigatório para aplicar escritas.
- Limite local de 10 requisições por minuto, sem retry automático.
- Leitura interna, em cache, de `/services` (caminho → id) e `/persons` (e-mail → agente).
- Testes unitários com HTTP mockado, smoke test via stdio e testes de integração pulados sem token.
- Scaffold do pacote `movidesk-server` (Fase 2).
