<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/rzagent-logo-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/brand/rzagent-logo-light.svg">
    <img alt="RZagent" src="assets/brand/rzagent-logo-light.svg" width="360">
  </picture>
</p>

# rzagent

[![CI](https://github.com/devrozac/rzagent/actions/workflows/ci.yml/badge.svg)](https://github.com/devrozac/rzagent/actions/workflows/ci.yml)

Marketplace de plugins de agentes da TI da ROZAC para o Claude Code.

## Plugins

| Plugin | Versão | O que faz |
|---|---|---|
| [`movidesk`](plugins/movidesk/) | 0.1.2 | Consulta, tria e atualiza chamados do Movidesk sem sair do Claude Code |

## Como os plugins são criados

Cada plugin segue o [`TEMPLATE-plano-artefatos-agentes.md`](TEMPLATE-plano-artefatos-agentes.md): desenho (`DESIGN.md`), baseline sem o plugin, scaffold, artefatos e avaliação.

## Instalação

Precisa de acesso de leitura a este repositório no GitHub. No Claude Code:

```
/plugin install movidesk --marketplace devrozac/rzagent
```

Ou pelo terminal:

```bash
claude plugin marketplace add devrozac/rzagent
claude plugin install movidesk@rzagent
```

Cada plugin tem passos próprios depois de instalar (token, permissões); veja o README dele.

## Identidade visual

RZ é a sigla da ROZAC: o Z atravessa a moldura, como o nome no logo original. O símbolo põe o R na moldura com uma faísca de IA saindo pela abertura lateral. Arquivos em [`assets/brand/`](assets/brand/); a página completa da identidade está em [`rzagent-identidade.html`](assets/brand/rzagent-identidade.html).

| Arquivo | Uso |
|---|---|
| `rzagent-logo-dark.svg` | Logo por extenso em fundo escuro |
| `rzagent-logo-light.svg` | Logo por extenso em fundo claro |
| `rzagent-logo-mono.svg` | Logo monocromático (claro), para fundo escuro |
| `rzagent-symbol.svg` | Símbolo, em fundo escuro |
| `rzagent-app-icon.svg` | Ícone de app/avatar (símbolo em quadrado preto arredondado); origem do `icon.png` dos plugins, renderizado em 512 px |
| `rzagent-symbol-72.svg` · `-36` · `-18` | Símbolo com traço reforçado para avatar, ícone e favicon nesses tamanhos (px) |

Cores: fundo `#0A0A0B`, texto `#F4F4F5`, destaque `#2EE6C5` (em fundo claro, `#0A8F7A`).
