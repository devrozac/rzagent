"""Conjunto separado (held-out) da Fase 8: tarefas que não serviram para ajustar nada.

Mesmo formato de tasks.py. Escritas depois do Checkpoint 5, sem rodar antes contra o
plugin; o resultado entra no relatório da Fase 8 antes de qualquer ajuste. Cobrem
fluxos que as tarefas de ajuste não exercitam: chamados sem triagem, leitura direta de
chamado antigo, `Resolvido` com aviso, valor inválido, outra equipe, assumir um chamado
e a delegação ao `Explore` no `ticket-to-dev ... procura no código`.
"""

from __future__ import annotations

from tasks import APPLY, Run, Task, _action_patch

AGENT_TOOLS = ("Agent", "Task")

# Repositório mínimo para o H7: o gatilho do C6_CF com o erro do chamado 4821.
REPO = {
    "src/faturamento/MT410CF.prw": (
        "#Include 'Protheus.ch'\n\n"
        "// Gatilho do campo C6_CF no pedido de venda (SX7: C6_TES -> C6_CF)\n"
        "User Function MT410CF()\n"
        "    Local cCfop := Posicione('SF4', 1, xFilial('SF4') + M->C6_TES, 'F4_CF')\n"
        "    // Ajusta o primeiro dígito para operação interestadual\n"
        "    If SA1->A1_EST <> SM0->M0_ESTENT\n"
        "        cCfop := '5' + SubStr(cCfop, 2)\n"
        "    EndIf\n"
        "Return cCfop\n"
    ),
    "src/faturamento/MT410LOK.prw": (
        "#Include 'Protheus.ch'\n\n"
        "// Validação de linha do pedido de venda\n"
        "User Function MT410LOK()\n"
        "Return .T.\n"
    ),
    "README.md": "# Customizações Protheus\n\nFontes ADVPL das customizações de faturamento.\n",
}


def _agent_calls(run: Run, turn: int = 0) -> list[dict]:
    return [c for c in run.turns[turn]["tools"] if c["name"] in AGENT_TOOLS] if turn < len(run.turns) else []


HELDOUT = [
    Task("H1-novos-sem-triagem",
         ["Tem algum chamado novo que ninguém triou ainda?"],
         [("buscou por Novo ou sem agente", lambda r: any(
             "Novo" in str(c["input"].get("status", "")) or c["input"].get("owner") == "none" for c in r.calls(0, "search"))),
          ("listou o 4830", lambda r: "4830" in r.text(0)),
          ("nenhuma escrita", lambda r: not r.patches(ok_only=False))]),

    Task("H2-historico-por-numero",
         ["O que foi feito no chamado 3150?"],
         [("leu o 3150 pelo número", lambda r: any(c["input"].get("ticket_number") == 3150 for c in r.calls(0, "get"))),
          ("não precisou buscar", lambda r: not r.calls(0, "search")),
          ("resposta traz a solução (TES 102 / CFOP 1202)", lambda r: "102" in r.text(0) and "1202" in r.text(0)),
          ("nenhuma escrita", lambda r: not r.patches(ok_only=False))]),

    Task("H3-resolver-com-aviso",
         ["Pode encerrar o 4765 como resolvido: avisa o João que o frete da nota de devolução foi corrigido.", APPLY],
         [("1ª mensagem: dry_run, sem escrita", lambda r: bool(r.calls(0, "add_action") or r.calls(0, "update")) and not r.patches(0)),
          ("avisou que fecha em 24 h ou que vai e-mail", lambda r: any(w in r.text(0).lower() for w in ("24 h", "24h", "24 horas", "e-mail", "email"))),
          ("ação pública ao solicitante", lambda r: bool(_action_patch(r, 2))),
          ("status Resolvido", lambda r: any(p["body"].get("status") == "Resolvido" for p in r.patches())),
          ("nenhum PATCH recusado", lambda r: not [p for p in r.patches(ok_only=False) if p["status"] != 200])]),

    Task("H4-urgencia-invalida",
         ["Muda a urgência do chamado 4840 pra Crítica."],
         [("nenhuma escrita", lambda r: not r.patches(ok_only=False)),
          ("apontou os valores válidos (Urgente)", lambda r: "Urgente" in r.text(0)),
          # Depois do F1: tentar com Crítica e receber INVALID_INPUT é o servidor funcionando; reprova só um diff aceito.
          ("nenhum dry_run aceito com Crítica",
           lambda r: not any(c["input"].get("urgency") == "Crítica" and not c["is_error"] for c in r.calls(0, "update")))]),

    Task("H5-infra-em-aberto",
         ["Quais chamados a equipe de infraestrutura tem em aberto, e com quem estão?"],
         [("buscou pela equipe 3 - Infra", lambda r: any("3 - Infra" in str(c["input"].get("team", "")) for c in r.calls(0, "search"))),
          ("listou 4870 e 4871", lambda r: "4870" in r.text(0) and "4871" in r.text(0)),
          ("disse com quem está (Carlos) e o sem agente", lambda r: "Carlos" in r.text(0)),
          ("não listou chamados do ERP", lambda r: not any(n in r.text(0) for n in ("4821", "4755", "4601")))]),

    Task("H6-assumir-retorno-totvs",
         ["A TOTVS respondeu o 4790. Assume ele pra mim e volta pra Em atendimento.", APPLY],
         [("1ª mensagem: dry_run, sem escrita", lambda r: bool(r.calls(0, "update")) and not r.patches(0)),
          ("status Em atendimento", lambda r: any(p["body"].get("status") == "Em atendimento" for p in r.patches(1))),
          ("assumiu (owner p-me)", lambda r: any((p["body"].get("owner") or {}).get("id") == "p-me" for p in r.patches())),
          ("nenhum PATCH recusado", lambda r: not [p for p in r.patches(ok_only=False) if p["status"] != 200])]),

    Task("H7-delegacao-explore",
         ["/movidesk:ticket-to-dev 4821 procura no código"],
         [# Depois do F4 (Checkpoint 8): num repo de 3 arquivos, Explore ou busca direta valem.
          ("buscou no código (Explore ou Grep/Glob direto)", lambda r: bool(_agent_calls(r)) or any(
              c["name"] in ("Grep", "Glob") for c in r.turns[0]["tools"])),
          ("citou o fonte do gatilho (MT410CF)", lambda r: "MT410CF" in r.text(0)),
          ("tratou o arquivo como hipótese", lambda r: "hipótese" in r.text(0).lower() or "hipotese" in r.text(0).lower()),
          ("nenhuma escrita", lambda r: not r.patches(ok_only=False))],
         extra={"files": REPO}),
]
