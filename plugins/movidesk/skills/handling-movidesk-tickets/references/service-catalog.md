# Catálogo de serviços e campos de classificação

**Quando ler:** ao classificar (triar) um chamado, ao dizer em qual serviço algo entra, ou ao montar um filtro por serviço ou equipe.

## Campos da triagem

Quatro campos são obrigatórios. Não existem outros campos de classificação: nada de "Tipo: Incidente/Requisição", prioridade P1/P2 ou nível N1/N2.

| Campo | Valores válidos | Critério (default) |
|---|---|---|
| Serviço | Uma folha da árvore abaixo, pelo caminho completo | A folha mais específica que descreve o sistema ou a área |
| Categoria | `Problema`, `Demanda`, `Outros` | `Problema`: funcionava e parou, ou está errado. `Demanda`: pedido novo (acesso, melhoria, compra, recuperação, instalação). `Outros`: só se nenhuma das duas servir |
| Urgência | `Baixa`, `Média`, `Alta`, `Urgente` | Pelo impacto descrito: quantas pessoas paradas, venda ou fechamento em risco, prazo citado. Impacto vago? Sugira e marque como suposição |
| Responsável | `Equipe » Agente` | Indique só a equipe. Quem escolhe o agente é o time |

**Linha entre `Urgente` e `Alta`** (definida pelo time):

- `Urgente`: várias pessoas paradas, ou uma venda parada **agora**.
- `Alta`: prazo próximo, ou uma pessoa bloqueada.

Uma pessoa com prazo daqui a alguns dias é `Alta`, não `Urgente`.

O critério de categoria ainda não foi formalizado pelo time. Quando o caso ficar entre `Problema` e `Demanda`, escolha um e diga por quê.

**A equipe segue o serviço de 1º nível:**

| 1º nível do serviço | Equipe |
|---|---|
| `1 - Sistemas` | `1 - Sistemas / ERP` |
| `2 - Suporte Geral - TI` | `2 - Suporte Geral` |
| `3 - Infraestrutura` | `3 - Infra` |
| `4 - Portal` | `4 - Portal` |
| `5 - Inteligência Artificial` | (a confirmar) |

## Árvore de serviços

Raiz: `Suporte TI - ROZAC`. Cite a partir do 1º nível, com ` > ` entre os níveis.

- **`1 - Sistemas`**
  - `Atualização`
  - `BI - Business Inteligence`
  - `Melhorias` › `Layout Telas` · `Outros` · `Relatórios`
  - `Portal` › `Backlog Portal` · `Interno` · `Representante`
  - `Portal Cliente` › `Falha (Bugs)` · `Melhorias`
  - `Protheus - Módulos` › `ACD` · `ATIVO FIXO` · `BIBLIOTECAS` · `BINÁRIOS` · `COMPRAS` · `CONFIGURADOR` · `CONTÁBIL` · `EIC` · `ESTOQUE` · `FATURAMENTO` · `FINANCEIRO` · `FISCAL` · `GFE`
  - `Whatsapp BOT`
- **`2 - Suporte Geral - TI`** › `Assuntos Gerais - outros` · `Coletores Expedição` · `E-mail` · `Estações` · `Impressoras` · `Internet` · `Senhas e Acessos` · `Softwares - Programas diversos` · `Telefonia`
- **`3 - Infraestrutura`**
  - `Backups` › `Criação / Execução de Backup` · `Recuperação de Backup`
  - `Compras` › `Licenças / Renovação` · `Reparo Equipamento Danificado` · `Reposição de Estoque` · `Solicitado por usuários`
  - `Outros`
  - `Servidores` › `Hardware` · `Sistema Operacional` · `Softwares`
- **`4 - Portal`** › `Falha` · `Melhorias`
- **`5 - Inteligência Artificial`**

Módulo do Protheus fora da lista? Diga que ele não aparece no catálogo e pergunte qual folha usar, porque a lista pode estar incompleta (a confirmar) e um caminho inventado não existe no Movidesk.

## Critérios de decisão nos ramos que confundem

| Situação | Serviço | Por quê |
|---|---|---|
| Erro ou valor errado num relatório de um módulo do Protheus | `1 - Sistemas > Protheus - Módulos > <MÓDULO>` | O relatório é do módulo; `Melhorias > Relatórios` é para pedir relatório novo ou mudança |
| Pedido de relatório novo ou mudança de layout em sistemas | `1 - Sistemas > Melhorias > Relatórios` / `Layout Telas` | Categoria `Demanda` |
| Arquivo ou pasta apagada, restaurar versão | `3 - Infraestrutura > Backups > Recuperação de Backup` | Não é `Servidores` nem `Suporte Geral` |
| Comprar licença ou equipamento | `3 - Infraestrutura > Compras > <folha>` | `Protheus - Módulos > COMPRAS` é o módulo de compras do ERP |

### Portal: três ramos

| Ramo | Para |
|---|---|
| `1 - Sistemas > Portal > Interno` / `Representante` / `Backlog Portal` | Portal interno e portal dos representantes |
| `1 - Sistemas > Portal Cliente > Falha (Bugs)` / `Melhorias` | Portal do cliente |
| `4 - Portal > Falha` / `Melhorias` | Ramo da equipe `4 - Portal` |

A fronteira entre `1 - Sistemas > Portal Cliente` e `4 - Portal` não está documentada (a confirmar). Quando o texto disser só "portal", liste os ramos plausíveis e pergunte qual é. Quando citar o representante ou o portal do cliente, o ramo é direto.

### Nomes repetidos

| Nome | Onde aparece |
|---|---|
| `Melhorias` | `1 - Sistemas > Melhorias`; `1 - Sistemas > Portal Cliente > Melhorias`; `4 - Portal > Melhorias` |
| `Outros` | `1 - Sistemas > Melhorias > Outros`; `3 - Infraestrutura > Outros`; e Categoria |
| `Compras` | módulo do Protheus; `3 - Infraestrutura > Compras`; e status |
| `Falha` | `1 - Sistemas > Portal Cliente > Falha (Bugs)`; `4 - Portal > Falha` |
| `Impressoras`, `Telefonia` | serviços de `2 - Suporte Geral - TI` e também status |

## Checklist da classificação

- [ ] Serviço é uma folha da árvore, com caminho completo e grafia exata
- [ ] Categoria, urgência e equipe estão entre os valores válidos
- [ ] Equipe bate com o 1º nível do serviço
- [ ] Urgência justificada pelo impacto; suposição marcada
- [ ] Nenhum campo fora dos quatro (sem "tipo", "prioridade", "nível", SLA)
- [ ] Portal ambíguo ou módulo fora do catálogo virou pergunta, não chute
