# Glossário — plugin `movidesk`

Guia de autoria: **não é carregado pelo agente**. Define um termo por conceito, usado igual em skills, descriptions de tools, templates, evals e README. Se um artefato precisar de um termo novo, ele entra aqui antes.

Convenções gerais:
- Conteúdo em pt-BR; identificadores (tools, parâmetros, campos de resposta, nomes de skill) em inglês.
- Termos de uso comum valem pelo contexto. "O time" no sentido das pessoas envolvidas ("validado com o time", "para o time") é aceito; a coluna "Evitar" mira o termo usado no lugar do conceito canônico, não toda ocorrência da palavra.
- Nomes que vêm do Movidesk mantêm a **grafia exata** da tela, entre crases: `BACKLOG`, `Aguardando – Retorno do cliente 1`. A comparação por nome na API quebra com qualquer diferença de maiúscula, espaço ou travessão.

## Termos do domínio

A coluna "Na API / código" usa os nomes de campo da API de Tickets; o contrato da Fase 4a confirma cada um.

| Termo canônico | Definição | Na API / código | Evitar |
|---|---|---|---|
| **chamado** | Registro de atendimento no Movidesk | `ticket` | ticket (no texto em pt-BR), incidente, requisição, caso |
| **número do chamado** | Identificador numérico que o dev e o solicitante veem e citam | `id` | código, ID do ticket |
| **protocolo** | Identificador textual alternativo do chamado | `protocol` | — |
| **solicitante** | Quem abriu o chamado e recebe as ações públicas | `clients` | cliente (exceto dentro do nome exato de justificativa), usuário final |
| **dev** | Pessoa da TI que usa o plugin no Claude Code | — | usuário (ambíguo com solicitante) |
| **agente** | Pessoa da TI com acesso ao Movidesk; pode ser responsável por chamados | `owner` | atendente, analista |
| **responsável** | Equipe e agente donos do chamado, no formato `Equipe » Agente` | `ownerTeam` + `owner` | dono, assignee |
| **equipe** | Grupo de agentes; segue o serviço de 1º nível | `ownerTeam` | time (para a equipe cadastrada no Movidesk), fila, N1/N2 |
| **status** | Estado do chamado como aparece na tela (`Em atendimento`, `BACKLOG`…) | `status` | situação, fase |
| **status base** | Agrupador fixo do Movidesk (Novo, Em atendimento, Parado, Resolvido, Fechado, Cancelado) | `baseStatus` | — |
| **justificativa** | Complemento obrigatório de `Aguardando` | `justification` | motivo, sub-status |
| **serviço** | Item da árvore `Suporte TI - ROZAC`, sempre citado pelo **caminho completo** (`1 - Sistemas > Protheus - Módulos > FATURAMENTO`) | `serviceFull` / `serviceFirstLevel` | tipo, categoria de serviço, serviço de software |
| **categoria** | `Problema`, `Demanda` ou `Outros` | `category` | tipo, incidente/requisição (ITIL) |
| **urgência** | `Baixa`, `Média`, `Alta` ou `Urgente` | `urgency` | prioridade, P1/P2, criticidade |
| **triagem** | Preencher serviço, categoria, urgência e responsável de um chamado | — | — (classificar e classificação são sinônimos aceitos) |
| **ação** | Entrada no histórico do chamado | `action` | comentário, nota, resposta |
| **ação interna** | Ação que o solicitante não vê (análise técnica) | `type = 1` | nota privada |
| **ação pública** | Ação enviada por e-mail ao solicitante | `type = 2` | resposta ao cliente |
| **painel** | Visão salva de chamados na tela do Movidesk (`NOVOS`, `CHAMADOS TOTVS`) | — | fila, view |
| **gatilho** | Automação configurada no Movidesk (lembrete de 24 h, fechamento automático) | — | regra, automação |
| **especificação de dev** | Saída do `/movidesk:ticket-to-dev`: contexto, repro, esperado × atual, critérios de aceite | — | ticket de dev, história |

## Termos do plugin

| Termo canônico | Definição | Evitar |
|---|---|---|
| **tool** | Função exposta pelo MCP server `movidesk`, citada pelo nome qualificado (`movidesk:movidesk_ticket_get`) | ferramenta, endpoint |
| **dry_run** | Modo padrão das tools de escrita: devolve o diff sem aplicar | simulação, preview |
| **diff** | O que a tool de escrita vai mudar (campo: antes → depois) | prévia |
| **workflow** | Skill disparada pelo dev com `/movidesk:<nome>` | comando (aceito só no README, para quem não conhece o termo) |
| **skill de conhecimento** | `handling-movidesk-tickets`, carregada pelo modelo quando relevante | guia, manual |
