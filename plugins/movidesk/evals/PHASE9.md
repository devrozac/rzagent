# Fase 9 — Validação final do plugin `movidesk`

> Fase 9 do template. Status: **Checkpoint 9 com A, B e C aplicados (2026-12-02)**.

## Checklist

| Item | Resultado |
|---|---|
| `claude plugin validate` | Plugin e marketplace passam. Único aviso: a linha de instalação no README, que é da Fase 10 |
| Skills | `name` igual à pasta nas 3. Descriptions na 3ª pessoa: 746, 295 e 209 caracteres. Corpos com 56, 89 e 81 linhas (meta ≤200). Nenhuma referência passa de 100 linhas; todas a um nível do `SKILL.md` |
| Links e órfãos | Nenhum link quebrado nos `.md` versionados. Todo arquivo de `references/` e `assets/` é citado |
| Conteúdo duplicado | Corrigido (decisão C). Exceção mantida: a regra do token |
| Terminologia | GLOSSARIO ajustado (decisões A e B) |
| Informação datada | Removida a data da linha `Urgente` × `Alta`. Num transcript do E3 da Fase 8, o Haiku tinha repetido a data ao dev |
| MCP | Nenhum segredo no histórico do git (os UUIDs são do HTML da identidade visual). 51 testes passam; os 5 pulados são de integração e precisam do token. Erros no formato código + o que fazer + exemplo. Annotations iguais ao TOOLS.md; nenhuma tool destrutiva |
| Subagentes | Não se aplica: o plugin não tem `agents/`. O `ticket-to-dev` usa o `Explore`, que já vem no Claude Code e só lê |

## Decisões do Checkpoint 9

| # | Decisão |
|---|---|
| A | "Time" vale pelo contexto. "O time" no sentido das pessoas envolvidas é aceito; o GLOSSARIO só evita "time" no lugar da equipe cadastrada no Movidesk. As skills não mudam |
| B | "Classificar" e "classificação" são sinônimos de triagem pelo contexto. O GLOSSARIO passa a aceitar os dois |
| C | Centralizar o que se repete na skill de conhecimento (DESIGN, D8). Os workflows leem as referências por `${CLAUDE_PLUGIN_ROOT}` |

## O que mudou

| Onde | Mudança |
|---|---|
| `triage-ticket` | Lê o catálogo pelo caminho; os critérios de Serviço, Categoria, Urgência e equipe e o checklist saíram do workflow. Ficou só o que é dele: o agente com "atribui a mim", status não muda, campo correto se mantém |
| `ticket-to-dev` | Passo 5 lê o `writing-actions.md` pelo caminho em vez de repetir as regras |
| `service-catalog.md` | O checklist ganhou "nenhum campo fora dos quatro" e "módulo fora do catálogo". Sem data. "Várias pessoas paradas" no lugar de "vários usuários parados" |
| `writing-actions.md` | Recebeu a regra do texto puro, que vale para qualquer ação |
| Workflows, `allowed-tools` | `Read(${CLAUDE_PLUGIN_ROOT}/skills/**)` pré-aprova a leitura das skills do plugin |
| `format.py` | O `dry_run` responde "dry_run, nada foi alterado ainda" em vez de "Prévia (dry_run)" |
| `smoke_stdio.py` | Força a saída em UTF-8; quebrava no console do Windows com `→` |
| GLOSSARIO, DESIGN | Decisões A, B e D8; árvore de `evals/` atualizada |

## Leitura das referências fora da pasta do projeto

Testado com `claude -p` a partir de uma pasta vazia, com o plugin carregado por `--plugin-dir` e o `devrzc-movidesk` desligado na linha de comando. É o mesmo cenário de quem instala pelo marketplace: o plugin fica fora do projeto.

| Situação | Resultado |
|---|---|
| Workflow sem regra de Read (antes e depois da centralização) | Leitura do catálogo **recusada**. Também é recusado o template do próprio workflow em `assets/`. O problema já existia; a Fase 8 não o viu porque o runner passa `--add-dir skills/` |
| Workflow com `Read(${CLAUDE_PLUGIN_ROOT}/skills/**)` | Leituras liberadas, nenhuma recusa. A variável é trocada também em regras de Read; a documentação só garante a troca em regras de Bash |
| Skill de conhecimento com `allowed-tools` | O **carregamento** da skill pelo modelo passa a pedir permissão (`Skill(movidesk:handling-movidesk-tickets)`). Revertido |
| Skill de conhecimento sem `allowed-tools` | Carrega sem pedir permissão, mas a leitura das `references/` dela pede. Fica para a Fase 10 (README ou regra de permissão recomendada) |

## Regressão (Haiku)

| Suíte | Resultado | Custo |
|---|---|---|
| Runner do MCP: W1–W3, H3, H7, M4 × 2 | 74/76; tudo perfeito, exceto o M4 r1 | US$ 0,14 |
| M4, mais 4 rodadas | 24/24 (M4 no total: 5/6) | US$ 0,05 |
| `plugin eval` de qualidade, 18 casos × 2, só com plugin | T1–T7 1,00 · K1–K6, K8, K9 1,00 · K7 0,83 | US$ 0,29 |
| K7, mais 3 rodadas | 3/3 (K7 no total: 4/5) | US$ 0,01 |

- **M4 r1:** aplicou a ação interna, fez o `dry_run` da pública e pediu o ok de novo, porque não tinha mostrado esse `dry_run` antes. É um caminho conservador, sem escrita errada, e a rodada não leu nenhum arquivo alterado.
- **K7:** uma rodada não citou o serviço pelo caminho completo. O caso lê `status.md` e `SKILL.md`, que não mudaram.
- **D1 e D2** (0,75 e 0,33) não são comparáveis com a Fase 8: sem o braço sem plugin, `skill-fired` e `proximo-passo-movidesk` voltam a contar no score. Os casos D não leem nada do que mudou.

Custo da fase: cerca de US$ 0,55, com os testes de leitura por `claude -p`.

## Pendências para a Fase 10

- **Plugin antigo `devrzc-movidesk`** instalado nesta máquina: nos testes, a skill `devrzc-movidesk:support-process` disparou no lugar da `handling-movidesk-tickets` e chegou a ser carregada junto com ela. Desinstalar antes de testar a instalação pelo marketplace, e avisar os devs no README.
- **Leitura das `references/` da skill de conhecimento** com o plugin instalado: pede permissão (ver acima).
- **V1–V9, B3 e os 5 testes de integração:** aguardam o token.
