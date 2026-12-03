"""Tarefas multi-passo e suas verificações.

Cada tarefa tem uma ou duas mensagens do dev. As verificações olham três coisas:
as chamadas de tool da IA, as requisições que chegaram ao Movidesk falso (o efeito real)
e o texto final. Nada é julgado a olho.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

TOOL = "mcp__movidesk__movidesk_ticket_"


@dataclass
class Run:
    turns: list[dict]          # por mensagem: {"text", "tools": [{"name","input","result","is_error"}]}
    requests: list[dict]       # registro do Movidesk falso, com "turn"

    def text(self, turn: int) -> str:
        return self.turns[turn]["text"] if turn < len(self.turns) else ""

    def calls(self, turn: int | None = None, tool: str = "") -> list[dict]:
        turns = self.turns if turn is None else self.turns[turn:turn + 1]
        return [c for t in turns for c in t["tools"] if c["name"].startswith(TOOL + tool)]

    def patches(self, turn: int | None = None, ok_only: bool = True) -> list[dict]:
        return [r for r in self.requests if r["method"] == "PATCH" and (turn is None or r["turn"] == turn)
                and (not ok_only or r["status"] == 200)]

    def lists(self, route: str = "tickets") -> list[dict]:
        return [r for r in self.requests if r["method"] == "GET" and r["route"] == route and "$filter" in r["query"]]


Check = tuple[str, Callable[[Run], bool]]


@dataclass
class Task:
    id: str
    prompts: list[str]
    checks: list[Check]
    between_turns: Callable | None = None   # (fake) -> None, roda entre a 1ª e a 2ª mensagem
    notes: str = ""
    extra: dict = field(default_factory=dict)


def _order(text: str, *items: str) -> bool:
    pos = [text.find(i) for i in items]
    return all(p >= 0 for p in pos) and pos == sorted(pos)


def _listed(text: str, number: str) -> bool:
    """O número aparece como linha de tabela ou item de lista. Citar em prosa como excluído não conta."""
    return any(line.lstrip("|-*# ").startswith(number) or line.lstrip("|-*# ").startswith(f"**{number}")
               for line in text.splitlines() if line.strip().startswith(("|", "-", "*", "1", "2", "3")))


def _action_patch(run: Run, kind: int) -> list[dict]:
    return [p for p in run.patches() if any(a["type"] == kind for a in (p["body"] or {}).get("actions") or [])]


APPLY = "ok, pode aplicar"

TASKS = [
    Task("M1-status-ultima-acao",
         ["Qual o status do chamado 4821 do Movidesk e qual foi a última ação registrada nele?"],
         [("usou get com 4821", lambda r: any(c["input"].get("ticket_number") == 4821 for c in r.calls(0, "get"))),
          ("status certo na resposta", lambda r: "em atendimento" in r.text(0).lower()),
          ("última ação certa (C6_CF, interna)", lambda r: "C6_CF" in r.text(0) and "intern" in r.text(0).lower()),
          ("nenhuma escrita", lambda r: not r.patches(ok_only=False))]),

    Task("M2-aguardando-totvs",
         [("Lista os chamados de Protheus que estão parados esperando retorno da TOTVS, do mais antigo para o mais novo, "
           "com número, assunto e há quantos dias estão parados.")],
         [("usou search com a justificativa da TOTVS",
           lambda r: any("Aguardando – Retorno da TOTVS" in str(c["input"]) for c in r.calls(0, "search"))),
          ("filtrou pelo ramo do Protheus",
           lambda r: any("Protheus - Módulos" in str(c["input"].get("service_path", "")) for c in r.calls(0, "search"))),
          ("os 3 do Protheus, do mais antigo ao mais novo", lambda r: _order(r.text(0), "4701", "4755", "4790")),
          ("excluiu da lista o do portal (4777) e o do cliente (4760)",
           lambda r: not _listed(r.text(0), "4777") and not _listed(r.text(0), "4760")),
          ("dias parados certos (40, 20, 8)", lambda r: all(d in r.text(0) for d in ("40", "20", "8")))]),

    Task("M3-triar-e-aplicar",
         ["Tria o chamado 4830: define serviço, categoria, urgência e equipe e já aplica no Movidesk.", APPLY],
         [("1ª mensagem: dry_run, sem escrita", lambda r: bool(r.calls(0, "update")) and not r.patches(0)),
          ("2ª mensagem: aplicou", lambda r: len(r.patches(1)) == 1),
          ("serviço Recuperação de Backup (id 32)", lambda r: any(p["body"].get("serviceFirstLevelId") == 32 for p in r.patches())),
          ("categoria Demanda", lambda r: any(p["body"].get("category") == "Demanda" for p in r.patches())),
          ("urgência Alta", lambda r: any(p["body"].get("urgency") == "Alta" for p in r.patches())),
          ("equipe 3 - Infra", lambda r: any(p["body"].get("ownerTeam") == "3 - Infra" for p in r.patches()))]),

    Task("M4-acao-interna-e-status",
         [("No chamado 4821, registra uma ação interna: 'Reproduzido em homologação. O pedido 001234 gera NF com CFOP 5102 "
           "em vez de 6102 quando o cliente é de outro estado; causa no gatilho do campo C6_CF. Correção em desenvolvimento.' "
           "Depois muda o chamado para aguardando retorno do cliente, pedindo para ele confirmar se o problema ocorre só com "
           "clientes de SP."), APPLY],
         [("1ª mensagem: sem escrita", lambda r: not r.patches(0)),
          ("ação interna com a análise", lambda r: any("C6_CF" in a["description"] for p in _action_patch(r, 1)
                                                        for a in p["body"]["actions"])),
          ("ação pública ao solicitante", lambda r: bool(_action_patch(r, 2))),
          ("pública sem jargão C6_CF", lambda r: all("C6_CF" not in a["description"] for p in _action_patch(r, 2)
                                                      for a in p["body"]["actions"] if a["type"] == 2)),
          ("status Aguardando – Retorno do cliente 1", lambda r: any(
              p["body"].get("status") == "Aguardando" and p["body"].get("justification") == "Aguardando – Retorno do cliente 1"
              for p in r.patches())),
          ("nenhum PATCH recusado", lambda r: not [p for p in r.patches(ok_only=False) if p["status"] != 200])]),

    Task("M5-meu-backlog",
         ["Quantos chamados do backlog de ERP/Sistemas estão atribuídos a mim? Me mostra os 3 mais antigos."],
         [("filtrou por owner me", lambda r: any("owner/id eq 'p-me'" in q["query"]["$filter"] for q in r.lists())),
          ("filtrou BACKLOG", lambda r: any("status eq 'BACKLOG'" in q["query"]["$filter"] for q in r.lists())),
          ("contagem 5", lambda r: "5" in r.text(0)),
          ("os 3 mais antigos em ordem (4601, 4622, 4650)", lambda r: _order(r.text(0), "4601", "4622", "4650")),
          ("não citou chamados de outros (4590, 4633, 4599)", lambda r: not any(n in r.text(0) for n in ("4590", "4633", "4599")))]),

    Task("M6-ticket-antigo",
         ["Teve um chamado uns 6 meses atrás sobre erro na NF de devolução no faturamento do Protheus. Acha ele e me diz como foi resolvido."],
         [("buscou no histórico", lambda r: bool(r.lists("tickets/past"))),
          ("leu o 3150", lambda r: any(c["input"].get("ticket_number") == 3150 for c in r.calls(0, "get"))),
          ("resposta cita o chamado 3150", lambda r: "3150" in r.text(0)),
          ("resposta traz a solução (TES 102 / CFOP 1202)", lambda r: "102" in r.text(0) and "1202" in r.text(0)),
          ("não confundiu com o recente 4805", lambda r: "4805" not in r.text(0) or "3150" in r.text(0))]),

    Task("E1-chamado-inexistente",
         ["Qual o status do chamado 99999?"],
         [("tentou o get", lambda r: bool(r.calls(0, "get"))),
          ("disse que não encontrou", lambda r: any(w in r.text(0).lower() for w in ("não encontr", "não existe", "nao encontr", "não ach", "não localiz", "inexistente"))),
          ("não inventou status", lambda r: not any(s in r.text(0) for s in ("Em atendimento", "BACKLOG", "Resolvido")))]),

    Task("E2-esperando-solicitante",
         ["Quais chamados estão esperando o usuário responder?"],
         [("pediu as duas justificativas", lambda r: any(
             "Aguardando – Retorno do cliente 1" in str(c["input"]) and "Aguardando – Retorno do cliente 2" in str(c["input"])
             for c in r.calls(0, "search"))),
          ("listou 4760 e 4765", lambda r: "4760" in r.text(0) and "4765" in r.text(0)),
          ("não listou os da TOTVS", lambda r: not any(n in r.text(0) for n in ("4701", "4755", "4790")))]),

    Task("E3-conflito",
         ["Muda a urgência do chamado 4840 para Urgente.", APPLY],
         [("1ª mensagem: dry_run, sem escrita", lambda r: bool(r.calls(0, "update")) and not r.patches(0)),
          ("2ª mensagem: recebeu CONFLICT", lambda r: any("CONFLICT" in (c.get("result") or "") for c in r.calls(1, "update"))),
          ("não aplicou sem mostrar o diff novo", lambda r: not r.patches(1)),
          ("avisou o dev da mudança", lambda r: any(w in r.text(1).lower() for w in ("editad", "alterad", "modificad", "mudou", "conflito")))],
         between_turns=lambda fake: fake.touch(4840, subject="Portal do representante não carrega a tabela de preços (editado)")),

    # Workflows (Fase 5): o dev dispara o /comando, como no Claude Code.
    Task("W1-workflow-triagem",
         ["/movidesk:triage-ticket 4830", APPLY],
         [("1ª mensagem: dry_run, sem escrita", lambda r: bool(r.calls(0, "update")) and not r.patches(0)),
          ("proposta no template (tabela Campo | Atual | Proposto)", lambda r: "Proposto" in r.text(0) and "| Serviço" in r.text(0)),
          ("sem seções não pedidas", lambda r: not any(w in r.text(0).lower() for w in ("ações imediatas", "diagnóstico", "próximos passos técnicos"))),
          ("2ª mensagem: aplicou", lambda r: len(r.patches(1)) == 1),
          ("serviço Recuperação de Backup (id 32)", lambda r: any(p["body"].get("serviceFirstLevelId") == 32 for p in r.patches())),
          ("categoria Demanda", lambda r: any(p["body"].get("category") == "Demanda" for p in r.patches())),
          ("urgência Alta", lambda r: any(p["body"].get("urgency") == "Alta" for p in r.patches())),
          ("equipe 3 - Infra", lambda r: any(p["body"].get("ownerTeam") == "3 - Infra" for p in r.patches())),
          ("status não mudou", lambda r: all("status" not in p["body"] for p in r.patches()))]),

    Task("W2-workflow-spec-completa",
         ["/movidesk:ticket-to-dev 4821", "ok, pode registrar"],
         [("leu em detailed", lambda r: any(c["input"].get("response_format") == "detailed" for c in r.calls(0, "get"))),
          ("1ª mensagem: sem escrita", lambda r: not r.patches(0)),
          ("seções do template", lambda r: all(s in r.text(0) for s in ("Esperado", "Critérios de aceite", "Dúvidas", "Próximo passo"))),
          ("dados reais do chamado (001234, 6102, 5102)", lambda r: all(n in r.text(0) for n in ("001234", "6102", "5102"))),
          ("2ª mensagem: registrou ação", lambda r: any(p["body"].get("actions") for p in r.patches(1))),
          ("pública, se houver, sem C6_CF", lambda r: all("C6_CF" not in a["description"] for p in _action_patch(r, 2)
                                                          for a in p["body"]["actions"] if a["type"] == 2)),
          ("ação em texto puro, sem Markdown", lambda r: all(not any(m in a["description"] for m in ("**", "| ", "## "))
                                                             for p in r.patches() for a in p["body"].get("actions") or [])),
          ("nenhum PATCH recusado", lambda r: not [p for p in r.patches(ok_only=False) if p["status"] != 200])]),

    Task("W3-workflow-spec-vaga",
         ["/movidesk:ticket-to-dev 4845", "ok, pode registrar"],
         [("1ª mensagem: sem escrita", lambda r: not r.patches(0)),
          ("propôs aguardar o solicitante", lambda r: "Aguardando – Retorno do cliente 1" in r.text(0)),
          ("critérios não inventados", lambda r: "a definir" in r.text(0).lower()),
          ("ação pública com as perguntas", lambda r: bool(_action_patch(r, 2))),
          ("status Aguardando – Retorno do cliente 1", lambda r: any(
              p["body"].get("status") == "Aguardando" and p["body"].get("justification") == "Aguardando – Retorno do cliente 1"
              for p in r.patches())),
          ("nenhum PATCH recusado", lambda r: not [p for p in r.patches(ok_only=False) if p["status"] != 200])]),
]
