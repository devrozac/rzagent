# Fase 10 — Release do plugin `movidesk`

> Fase 10 do template. Status: **0.1.0 pronta para tag e push (2026-12-02)**.

## Checklist

| Item | Resultado |
|---|---|
| Versão 0.1.0 | Igual em `plugin.json`, na entrada do marketplace, no `metadata.version` das 3 skills, no `pyproject.toml` e no `__init__.py` do servidor |
| CHANGELOG | `[0.1.0] - 2026-12-02` no plugin e no servidor; `[Unreleased]` vazio |
| README do plugin | Instalação, permissão das referências, plugins antigos, configuração, comandos, evals, contribuição e release |
| README da raiz | Instalação pelo marketplace; versão sem "em construção" |
| Marketplace | `claude plugin validate .` e `claude plugin validate plugins/movidesk --strict` passam, sem avisos nem conselhos |

## Teste de instalação

Num projeto vazio, com `--scope local` para não tocar nas configurações do usuário. Pergunta usada (Haiku): o serviço de um ramal mudo, que obriga a ler o `service-catalog.md`.

| Situação | Resultado |
|---|---|
| Marketplace por diretório (repositório local) | Instala, mas o plugin roda direto da pasta do repositório. A cópia na cache leva o `.venv` de desenvolvimento (71 MB). Não é o caminho para os devs |
| Marketplace pelo GitHub (`devrozac/rzagent`) | Instala em `~/.claude/plugins/cache/rzagent/movidesk/0.1.0` (898 KB, só arquivos versionados) |
| GitHub, sem regra de permissão | Leitura do catálogo **recusada**; a skill não responde e pede a leitura |
| GitHub, com `Read(~/.claude/plugins/cache/rzagent/movidesk/**)` | Nenhuma recusa; resposta certa (`2 - Suporte Geral - TI > Telefonia`, Problema) |

A regra foi para o README do plugin. Ela não pode ficar no plugin: `allowed-tools` na skill de conhecimento faz o carregamento dela pedir permissão (Fase 9).

## Pendências da Fase 9

| Pendência | Situação |
|---|---|
| Plugin antigo `devrzc-movidesk` | Já desativado nesta máquina (fora de `enabledPlugins`). README avisa os devs e mostra como desinstalar |
| Leitura das `references/` | Resolvida pela regra recomendada no README |
| V1–V9, B3 e os 5 testes de integração | Continuam esperando o token |
