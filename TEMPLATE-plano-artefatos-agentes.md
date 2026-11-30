# Template: plano de criação de artefatos para agentes
### Plugins · Skills · Subagentes · MCP servers · Hooks

> **Como usar:** preencha o **Briefing** (seção 0) e entregue este arquivo ao Claude Code com:
> *"Leia o TEMPLATE-plano-artefatos-agentes.md e execute a partir da Fase 0."*
> Campo do briefing deixado em branco vira pergunta na Fase 0.
> Execute **fase por fase**, parando em cada 🛑 para revisão. Fases marcadas **[se aplicável]** são puladas quando a arquitetura definida na Fase 0 não incluir aquele tipo de artefato.

---

## 0. Briefing (preencher)

| Campo | Valor |
|---|---|
| **Nome** (slug: minúsculas, números e hífen) | |
| **Domínio** (ex.: arquitetura backend, integração com ERP, suporte, finanças) | |
| **Objetivo em uma frase** (o que o agente passa a fazer bem) | |
| **Problemas que resolve hoje** (dores concretas, com exemplos) | |
| **Quem usa e onde** (eu, time, empresa; Claude Code, claude.ai, API, outros agentes) | |
| **Sistemas externos envolvidos** (APIs, bancos, SaaS), se houver | |
| **Fora do escopo** | |
| **Destino** (pessoal `~/.claude/`, projeto `.claude/`, plugin pessoal, marketplace da empresa) | |
| **Idioma do conteúdo** | |
| **Stack para código** (MCP server, scripts), se houver | |
| **Modelos-alvo** (para os testes) | |
| **Licença** | |

---

## 1. Padrões de referência

Siga as fontes nesta ordem. **Antes de começar, confira nas fontes a versão atual de cada uma** e registre no `DESIGN.md` (Fase 0), porque essas especificações evoluem rápido.

1. **Agent Skills open standard**: agentskills.io/specification
2. **Skill authoring best practices** (Anthropic): platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices
3. **Claude Code**: skills, subagentes, hooks e plugins em code.claude.com/docs
4. **Model Context Protocol**: modelcontextprotocol.io/specification (use a revisão mais recente) e os SDKs oficiais
5. **Writing effective tools for agents** (Anthropic Engineering): para desenhar tools de MCP

---

## 2. Princípios gerais

| Princípio | Na prática |
|---|---|
| **Escolher o tipo certo de artefato** | Cada necessidade vai para o artefato feito para ela (seção 3). Não se força conhecimento num MCP nem integração numa skill. |
| **Composição > monólito** | Peças pequenas e focadas, que funcionam juntas e sozinhas. Nenhuma presume ser a única ativa. |
| **Guiado por avaliação** | Mede-se o comportamento **sem** o artefato antes de construir. Só se constrói o mínimo para fechar as lacunas medidas. |
| **Progressive disclosure** | Só o essencial fica sempre no contexto. O detalhe é carregado sob demanda, e o determinístico roda como script, sem ocupar contexto. |
| **Concisão** | Só entra o que o modelo não sabe: critérios, convenções, defaults, trade-offs, sinais de alerta. |
| **Default com válvula de escape** | Recomenda um caminho e diz quando fugir dele, em vez de listar opções. |
| **Graus de liberdade calibrados** | Heurística quando há várias respostas válidas; template quando o formato importa; script exato quando a operação é frágil. |
| **Loops de feedback** | Tarefas críticas seguem validar → corrigir → repetir, e só avançam quando a validação passa. |
| **Portabilidade onde dá** | Recurso específico de um cliente só onde agrega. O resto segue padrões abertos. |
| **Segurança por padrão** | Menor privilégio, sem segredos em artefatos, ações destrutivas sinalizadas e confirmadas. |

---

## 3. Guia de decisão: qual artefato para qual necessidade

| Necessidade | Artefato | Por quê |
|---|---|---|
| Ensinar **como fazer bem** (critérios, convenções, decisões) e o modelo decidir quando usar | **Skill de conhecimento** | É carregada só quando relevante, é portável entre agentes e não precisa de infraestrutura |
| Um **processo repetível** que eu disparo de propósito (revisão, relatório, release) | **Skill de workflow** (`/comando`) | Passos e checklist fixos, invocada só por mim, e pode rodar isolada num subagente |
| Trabalho **isolado e verboso** (varrer repo, auditar, rodar testes) que deve devolver só um resumo | **Subagente** | Contexto próprio, ferramentas restritas, devolve só o resultado |
| **Acessar sistemas externos**: ler dados, executar ações, integrar APIs ou bancos | **MCP server** | Dá capacidade nova ao agente, com contrato padronizado, e funciona em qualquer cliente MCP |
| Uma **garantia determinística** em eventos (formatar ao editar, bloquear comando perigoso) | **Hook** | Roda sempre, sem depender de o modelo lembrar |
| **Distribuir e versionar** um conjunto dos itens acima | **Plugin** | É a unidade de empacotamento, instalação e versão |

Regra prática: **MCP dá a capacidade, a skill ensina a usar bem, o subagente isola o trabalho pesado, o hook garante o inegociável, e o plugin empacota tudo.**

---

## 4. Padrões por tipo de artefato

### 4.1 Skills de conhecimento

- **Frontmatter portável:** `name` e `description` obrigatórios. Opcionais da spec: `license`, `compatibility`, `metadata` (use `metadata.version` para semver).
- **`name`:** minúsculas, números e hífen, ≤64 caracteres, igual à pasta, sem as palavras `anthropic` ou `claude`. Prefira **gerúndio** (`designing-apis`, `reconciling-invoices`). Evite nomes vagos (`helper`, `utils`, `data`).
- **`description`:** em terceira pessoa, diz **o que faz + quando usar**, com o caso principal no começo, ≤1024 caracteres. Usa termos que o usuário realmente digita e deixa claro quando **não** se aplica, se houver vizinha parecida.
- **Corpo:** ≤500 linhas (meta ≤200). O `SKILL.md` é um sumário que aponta para `references/` e diz **quando** ler cada arquivo.
- **Referências:** a um nível do `SKILL.md`. Arquivo com mais de 100 linhas ganha sumário. Organize por domínio ou variante (ex.: `references/stacks/<stack>.md`), para que só o relevante seja lido.
- **Esqueleto de referência:** quando ler → default → critérios de decisão (tabela ou árvore) → trade-offs → sinais de alerta → gatilho para revisitar → checklist.
- **Autocontida:** não referencia arquivos de outra skill.

### 4.2 Skills de workflow (Claude Code)

- Nome no **imperativo** (vira `/plugin:nome`).
- `disable-model-invocation: true` (só o usuário dispara). `argument-hint` quando recebe alvo.
- Processos pesados ou verbosos usam `context: fork` + `agent: <subagente>`.
- **Passos numerados + checklist copiável + loop de validação** antes da entrega. Template de saída em `assets/`.
- Contexto dinâmico (`` !`comando` ``) só quando ajuda, com comandos que não falham (`|| true`). Scripts próprios são chamados via `${CLAUDE_SKILL_DIR}` e pré-aprovados com `allowed-tools`.

### 4.3 Subagentes (`agents/`)

- `name` e `description` **curtos**: as descriptions somadas pesam no startup.
- `tools` com **menor privilégio** (revisor = só leitura).
- `skills:` para pré-carregar skills de conhecimento.
- O prompt diz o que fazer, como priorizar e o **formato do resumo** que devolve.
- Em plugins, `hooks`, `mcpServers` e `permissionMode` são ignorados nos agentes: hooks vão em `hooks/hooks.json` e MCP em `.mcp.json`.

### 4.4 MCP servers [se aplicável]

**Protocolo e transporte**
- SDK oficial da stack do briefing, mirando a **revisão mais recente da spec**. Confira o changelog: revisões recentes mudaram o comportamento do transporte HTTP.
- **stdio** para uso local. No stdio, stdout é reservado ao protocolo e logs vão para stderr.
- **Streamable HTTP** para uso remoto. O transporte HTTP+SSE antigo está depreciado.
- Servidor remoto valida o header `Origin` e usa a autorização baseada em OAuth da spec.

**Design de tools**
- **Poucas tools, focadas em fluxos de alto impacto.** Não é para espelhar endpoint por endpoint da API. Operações de vários passos viram uma chamada só.
- **Namespace** por serviço e recurso (`<servico>_<recurso>_<acao>`).
- **Parâmetros inequívocos** (`customer_id`, não `user`).
- **Respostas com alto sinal.** Ofereça modo `concise`/`detailed`. Paginação, filtros e truncamento com defaults sensatos; ao truncar, oriente buscas mais estreitas.
- **Erros acionáveis:** o que deu errado, o que mudar e um exemplo de entrada correta.
- **Descriptions como para um colega novo.** Schemas estritos de entrada e saída. Annotations marcando ações destrutivas ou de mundo aberto.
- Avalie se cabem **resources** (dados para leitura) e **prompts** (templates acionados pelo usuário) além de tools.

**Segurança e operação**
- Segredos só por variável de ambiente, nunca no código ou no `.mcp.json`. Credenciais com escopo mínimo.
- Valide e sanitize toda entrada. Rate limiting e timeouts para chamadas externas.
- Ações destrutivas exigem confirmação explícita ou ficam fora do MVP.
- Logs estruturados sem dado sensível.

**Estrutura sugerida**
```
mcp/<nome>-server/
├── src/            # tools/, resources/, prompts/, clients/ (integração externa), config/
├── test/           # unitários + integração contra sandbox/mocks
├── evals/          # tarefas multi-passo verificáveis
├── README.md       # instalação, variáveis de ambiente, tools disponíveis
└── CHANGELOG.md
```

### 4.5 Hooks [se aplicável]

- Só para garantias **determinísticas**: formatar, validar, bloquear, notificar.
- Rápidos, idempotentes, com mensagem de erro clara.
- Nunca carregam conhecimento: isso é papel de skill.
- Em plugin, vão em `hooks/hooks.json`.

### 4.6 Plugin (empacotamento)

```
<nome>/
├── .claude-plugin/
│   └── plugin.json          # nome, versão (semver), descrição, autor, licença
├── skills/
│   ├── <skill-de-conhecimento>/   SKILL.md · references/ · scripts/ (opcional)
│   └── <skill-de-workflow>/       SKILL.md · assets/ · scripts/ (opcional)
├── agents/                  # subagentes
├── hooks/hooks.json         # se houver
├── .mcp.json                # se houver MCP (local ou remoto)
├── mcp/                     # código do(s) MCP server(s), se for próprio
├── evals/                   # casos no formato do `claude plugin eval`
├── DESIGN.md                # decisões da Fase 0
├── GLOSSARIO.md             # guia de autoria (não carregado pelo agente)
├── README.md
└── CHANGELOG.md
```

Se o destino não for plugin, use a mesma organização interna em `~/.claude/` ou `.claude/`.

---

## 5. Convenções transversais

- **Terminologia única:** o `GLOSSARIO.md` define um termo por conceito, usado em tudo.
- **Sem informação datada** no conteúdo carregado pelo agente. Padrão antigo vai numa seção recolhida "Padrões antigos".
- **Caminhos com `/`.** Nomes de arquivo descritivos.
- **Scripts:** resolvem o erro em vez de devolver o problema ao modelo, sem constantes mágicas, dependências declaradas, e a instrução diz se o arquivo é para **executar** ou **ler**.
- **MCP referenciado por nome qualificado** nas skills (`Servidor:nome_da_tool`).
- **Versionamento:** semver em todos os artefatos e CHANGELOG atualizado a cada release.

---

## 6. Regras de trabalho para você (Claude Code)

1. Uma fase por vez. Em cada 🛑, mostre a árvore criada, as contagens de linhas e o tamanho das descriptions, e espere meu ok.
2. Não invente convenção fora deste template ou do briefing: pergunte.
3. Toda regra nos artefatos explica **por quê** existe. Evite MUST/NEVER em caixa alta.
4. Exemplos concretos e curtos. Código só onde ilustra melhor que texto, ou no MCP/scripts, que são código por natureza.
5. Commits por fase em Conventional Commits (`feat(<artefato>): ...`).
6. Ao corrigir algo apontado nos evals, **generalize a correção**. Nada de remendo que só serve para um caso de teste.

---

## Fase 0: Briefing e desenho

1. Leia o briefing e pergunte o que estiver em branco ou ambíguo.
2. Confira a versão atual de cada fonte da seção 1.
3. Com o guia da seção 3, proponha a **arquitetura de artefatos** no `DESIGN.md`:
   - lista de skills de conhecimento (nome, o que cobre, fronteira com as vizinhas)
   - lista de workflows (nome, o que entrega, onde roda)
   - subagentes (função, skills pré-carregadas, ferramentas)
   - MCP servers (sistema externo, tools previstas, transporte, autenticação)
   - hooks (evento, garantia)
   - MVP × backlog: o backlog só entra se a baseline mostrar lacuna
   - versões das especificações usadas
4. Proponha a árvore de pastas final.

🛑 **Checkpoint 0:** DESIGN.md aprovado.

---

## Fase 1: Baseline

1. Escreva **cenários realistas** (com contexto, restrições e dados concretos):
   - ≥5 para o artefato central
   - ≥3 por skill de conhecimento
   - ≥2 por workflow
   - para MCP: ≥5 **tarefas multi-passo com resultado verificável**
2. Rode **sem** os artefatos. Para MCP, rode com o acesso que existe hoje (ou nenhum). Registre em `evals/BASELINE.md`: acertos, respostas genéricas, lacunas, overengineering e passos que o modelo refaz sempre (candidatos a script ou tool).
3. Liste as **lacunas por artefato**. Elas definem o conteúdo. O que o modelo já acerta não entra.
4. Revise o MVP × backlog à luz da baseline.

🛑 **Checkpoint 1**

---

## Fase 2: Scaffold

1. Crie a árvore aprovada com arquivos mínimos (título + TODO de uma linha).
2. Preencha `plugin.json` (versão `0.1.0`), README (esqueleto), CHANGELOG e GLOSSARIO.
3. Se for plugin: `claude plugin validate <dir>` passando.

🛑 **Checkpoint 2**

---

## Fase 3: Skills de conhecimento [se aplicável]

Uma por vez, começando pela central:
1. Description (seção 4.1).
2. Corpo:
   - postura e papel
   - regras de comportamento com o porquê
   - **roteamento condicional** ("Fazendo X? → leia A. Revisando Y? → leia B.")
   - formato das respostas
3. Referências cobrindo **só** as lacunas da Fase 1, no esqueleto padrão.
4. Rode os cenários **com** a skill e compare com a baseline.

🛑 **Checkpoint 3** (um por skill)

---

## Fase 4: MCP servers [se aplicável]

1. **Contrato antes do código:** liste em `mcp/<nome>-server/TOOLS.md` cada tool com nome, propósito, parâmetros, formato de resposta (concise/detailed), erros e annotations. Desenhe a partir das tarefas da baseline, não da lista de endpoints da API.
2. 🛑 **Checkpoint 4a:** contrato aprovado.
3. Implemente com o SDK oficial: config por variáveis de ambiente, cliente da integração isolado das tools, validação de entrada, timeouts e erros acionáveis.
4. Testes unitários e de integração (sandbox ou mocks). Inspeção manual com o MCP Inspector.
5. Registre no `.mcp.json` do plugin, se for o caso, sem segredos.
6. Se houver skill de conhecimento associada, ela ensina **quando e como** usar as tools, citando-as pelo nome qualificado.

🛑 **Checkpoint 4b**

---

## Fase 5: Skills de workflow [se aplicável]

Para cada workflow: passos numerados, checklist copiável, loop de validação, template em `assets/` e, quando for pesado, `context: fork` + `agent`.

🛑 **Checkpoint 5**

---

## Fase 6: Subagentes [se aplicável]

Para cada agente: description curta, `tools` com menor privilégio, `skills:` pré-carregadas e o formato do resumo de retorno.

🛑 **Checkpoint 6**

---

## Fase 7: Hooks [se aplicável]

Para cada hook: evento, garantia, comportamento em caso de falha, e testes manuais documentados no README.

🛑 **Checkpoint 7**

---

## Fase 8: Avaliação

Use o formato de casos do `claude plugin eval` quando for plugin. Se a skill `skill-creator` estiver disponível, siga o fluxo dela para as skills.

1. **Qualidade:** cenários da Fase 1 viram casos com **asserções verificáveis**. Compare artefato × baseline.
2. **Disparo** (skills de conhecimento): 20 queries por skill, sendo 10 que devem disparar e 10 quase-acertos que não devem.
3. **Delegação:** workflows e pedidos caem no subagente certo.
4. **MCP:** tarefas multi-passo num loop de agente, medindo acerto, número de chamadas de tool, tokens, tempo e erros. Leia os transcripts e use um conjunto separado (held-out) para não ajustar demais aos casos de teste.
5. **Multimodelo:** rode nos modelos-alvo do briefing. O modelo menor recebe orientação suficiente? O maior não fica explicando demais?
6. Mostre os resultados **antes** de ajustar.

🛑 **Checkpoint 8**

---

## Fase 9: Validação final

- [ ] `claude plugin validate` limpo (se plugin)
- [ ] Skills: `name` igual à pasta, description em terceira pessoa com ≤1024 caracteres, corpo dentro da meta, sumário em referências com mais de 100 linhas, referências a um nível
- [ ] Links: todo caminho citado existe, e nada órfão em `references/` ou `assets/`
- [ ] Nenhum conteúdo duplicado entre artefatos
- [ ] Terminologia conferida contra o GLOSSARIO
- [ ] Nenhuma informação datada fora de "Padrões antigos"
- [ ] MCP: nenhum segredo versionado, testes passando, erros acionáveis, annotations em ações destrutivas
- [ ] Subagentes com menor privilégio

🛑 **Checkpoint 9**

---

## Fase 10: Release

- Versão `0.1.0` em `plugin.json`, no `metadata.version` das skills e no pacote do MCP.
- CHANGELOG com a entrada inicial.
- README: o que é, artefatos incluídos (e o papel de cada tipo), instalação, variáveis de ambiente, comandos, como rodar os evals, como contribuir.
- Se for para marketplace: adicionar a entrada e validar.

---

## Definição de pronto

- [ ] DESIGN.md aprovado, com a arquitetura de artefatos justificada pelo guia da seção 3
- [ ] Baseline registrada, e todo conteúdo e toda tool justificados por uma lacuna medida
- [ ] Todos os artefatos do MVP criados e válidos nos seus padrões
- [ ] Evals de qualidade, disparo, delegação e MCP rodados nos modelos-alvo e revisados
- [ ] Validação final limpa
- [ ] Versionado com README e CHANGELOG
