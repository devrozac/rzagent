"""Dados fictícios do Movidesk falso: catálogo, pessoas e chamados desenhados para as tarefas.

Cada tarefa tem distratores, para que acertar dependa de filtrar certo, e não de pegar
tudo: um chamado de portal esperando a TOTVS (M2), backlog de outra pessoa e de outra
equipe (M5), uma devolução recente que não é a de 6 meses atrás (M6).
Datas são relativas a "agora", para os dias sem atualização serem estáveis.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

ROOT = "Suporte TI - ROZAC"
ERP, INFRA, PORTAL, GERAL = "1 - Sistemas / ERP", "3 - Infra", "4 - Portal", "2 - Suporte Geral"
TEAMS = [ERP, GERAL, INFRA, PORTAL]

# id, nome, pai, selecionável
_SERVICES = [
    (1, ROOT, None, False),
    (10, "1 - Sistemas", 1, False),
    (11, "Protheus - Módulos", 10, False),
    (12, "FATURAMENTO", 11, True), (13, "FISCAL", 11, True), (16, "COMPRAS", 11, True),
    (14, "Portal", 10, False), (15, "Representante", 14, True), (19, "Interno", 14, True),
    (17, "Melhorias", 10, False), (18, "Relatórios", 17, True),
    (20, "2 - Suporte Geral - TI", 1, False), (21, "Impressoras", 20, True), (22, "Senhas e Acessos", 20, True),
    (30, "3 - Infraestrutura", 1, False),
    (31, "Backups", 30, False), (32, "Recuperação de Backup", 31, True), (33, "Criação / Execução de Backup", 31, True),
    (34, "Servidores", 30, False), (35, "Hardware", 34, True),
    (40, "4 - Portal", 1, False), (41, "Falha", 40, True), (42, "Melhorias", 40, True),
]

PERSONS = [
    {"id": "p-me", "businessName": "Dev Eu", "profileType": 1, "emails": [{"email": "eu@rozac.com.br"}], "teams": [ERP]},
    {"id": "p-ana", "businessName": "Ana Lima", "profileType": 1, "emails": [{"email": "ana@rozac.com.br"}], "teams": [ERP]},
    {"id": "p-infra", "businessName": "Carlos Infra", "profileType": 1, "emails": [{"email": "carlos@rozac.com.br"}], "teams": [INFRA]},
    {"id": "c-maria", "businessName": "Maria Souza", "profileType": 2, "emails": [{"email": "maria@rozac.com.br"}], "teams": []},
    {"id": "c-joao", "businessName": "João Lima", "profileType": 2, "emails": [{"email": "joao@rozac.com.br"}], "teams": []},
    {"id": "c-rep", "businessName": "Paulo Representante", "profileType": 2, "emails": [{"email": "paulo@rozac.com.br"}], "teams": []},
]

STATUSES = {
    "Novo": "New", "BACKLOG": "New", "Agendado": "New", "Em atendimento": "InAttendance", "A COMPILAR": "InAttendance",
    "Compras": "InAttendance", "Aguardando": "Stopped", "Aprovação Resolvido": "Stopped", "Pausado": "Stopped",
    "PRIORIZAR": "Stopped", "Impressoras": "Stopped", "Telefonia": "Stopped", "Resolvido": "Resolved",
    "Cancelado": "Canceled", "Fechado": "Closed",
}
JUSTIFICATIONS = {
    "Aguardando": ["Aguardando – Retorno do cliente 1", "Aguardando – Retorno do cliente 2",
                   "Aguardando – Retorno da TOTVS", "Aguardando – Sem Resposta a 2 dias!"],
}
CATEGORIES = ["Problema", "Demanda", "Outros"]
URGENCIES = ["Baixa", "Média", "Alta", "Urgente"]


def api_dt(days_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3]


def services() -> list[dict]:
    return [{"id": i, "name": n, "parentServiceId": p, "allowSelection": 3 if s else 0, "isActive": True}
            for i, n, p, s in _SERVICES]


def service_full(service_id: int | None) -> list[str]:
    by_id = {i: (n, p) for i, n, p, _ in _SERVICES}
    names, cur = [], service_id
    while cur:
        n, cur = by_id[cur]
        names.append(n)
    return list(reversed(names))


def _person(pid: str | None) -> dict | None:
    for p in PERSONS:
        if p["id"] == pid:
            return {"id": p["id"], "businessName": p["businessName"], "email": p["emails"][0]["email"]}
    return None


_action_seq = [100]


def _action(kind: str, author: str, days_ago: float, text: str) -> dict:
    _action_seq[0] += 1
    return {"id": _action_seq[0], "type": 2 if kind == "public" else 1, "description": text,
            "createdDate": api_dt(days_ago), "createdBy": _person(author), "isDeleted": False}


def _ticket(tid, subject, status, just, svc, team, owner, created, updated, requester, actions,
            category="Problema", urgency="Média") -> dict:
    return {
        "id": tid, "protocol": None, "subject": subject, "status": status, "baseStatus": STATUSES[status],
        "justification": just, "category": category, "urgency": urgency,
        "serviceFirstLevelId": svc, "serviceFull": service_full(svc),
        "ownerTeam": team, "owner": _person(owner),
        "clients": [_person(requester)], "createdBy": _person(requester),
        "createdDate": api_dt(created), "lastUpdate": api_dt(updated), "resolvedIn": None, "closedIn": None,
        "actions": actions,
    }


def tickets() -> list[dict]:
    _action_seq[0] = 100
    T = _ticket
    return [
        # M1 / M4
        T(4821, "NF com CFOP errado para cliente de outro estado", "Em atendimento", None, 12, ERP, "p-me", 10, 3, "c-maria", [
            _action("public", "c-maria", 10, "Ao faturar o pedido 001234 para um cliente do PR, a NF sai com CFOP 5102 em vez de 6102."),
            _action("internal", "p-me", 3, "Analisando o gatilho do campo C6_CF no pedido de venda."),
        ], urgency="Alta"),
        # M3: novo, sem triagem
        T(4830, "Recuperar pasta apagada no servidor de arquivos", "Novo", None, None, None, None, 0.1, 0.1, "c-joao", [
            _action("public", "c-joao", 0.1,
                    "Apaguei sem querer a pasta 'Fechamento 2026-11' do servidor de arquivos (\\\\srv-arquivos\\financeiro) "
                    "ontem por volta das 17h. Preciso dela até sexta para fechar o mês. Só eu uso essa pasta."),
        ], category=None, urgency=None),
        # E3: conflito
        T(4840, "Portal do representante não carrega a tabela de preços", "Em atendimento", None, 15, ERP, "p-me", 2, 1, "c-rep", [
            _action("public", "c-rep", 2, "A tela de tabela de preços do portal fica carregando e não abre."),
        ], urgency="Alta"),
        # W3: pedido vago, para o /movidesk:ticket-to-dev
        T(4845, "Melhorar tela de pedidos", "Novo", None, 42, PORTAL, None, 1, 1, "c-rep", [
            _action("public", "c-rep", 1, "Os clientes reclamam que a tela de pedidos é ruim. Precisa melhorar."),
        ], category="Demanda"),
        # M2: esperando a TOTVS (Protheus) + distratores
        T(4701, "SPED Fiscal rejeitando registro C170 após atualização", "Aguardando", "Aguardando – Retorno da TOTVS", 13, ERP, "p-ana", 55, 40, "c-maria", [
            _action("internal", "p-ana", 40, "Aberto ticket na TOTVS 18233; aguardando patch."),
        ]),
        T(4755, "Erro ao transmitir NF-e após patch de outubro", "Aguardando", "Aguardando – Retorno da TOTVS", 12, ERP, "p-me", 25, 20, "c-maria", [
            _action("internal", "p-me", 20, "Chamado TOTVS 18410 aberto com o log da rejeição."),
        ]),
        T(4790, "Pedido de compra não gera alçada de aprovação", "Aguardando", "Aguardando – Retorno da TOTVS", 16, ERP, "p-ana", 12, 8, "c-joao", [
            _action("internal", "p-ana", 8, "Confirmado bug padrão; TOTVS 18502."),
        ]),
        T(4777, "Integração do portal com o Protheus fora do ar", "Aguardando", "Aguardando – Retorno da TOTVS", 15, ERP, "p-me", 35, 30, "c-rep", [
            _action("internal", "p-me", 30, "Webservice da TOTVS fora; chamado aberto."),
        ]),
        # M2 distrator / E2: esperando o solicitante (1 e 2)
        T(4760, "Livro fiscal de entradas com valor divergente", "Aguardando", "Aguardando – Retorno do cliente 1", 13, ERP, "p-me", 18, 15, "c-maria", [
            _action("public", "p-me", 15, "Pode enviar o número das notas com divergência?"),
        ]),
        T(4765, "Devolução de compra com valor de frete errado", "Aguardando", "Aguardando – Retorno do cliente 2", 12, ERP, "p-ana", 9, 5, "c-joao", [
            _action("public", "p-ana", 5, "Consegue confirmar se o frete foi destacado na nota de origem?"),
        ]),
        # M5: backlog ERP meu (5), de outra pessoa (2), de outra equipe (1)
        T(4601, "Relatório de comissões por representante", "BACKLOG", None, 18, ERP, "p-me", 60, 50, "c-maria", [], category="Demanda", urgency="Baixa"),
        T(4622, "Campo de observação no pedido de venda", "BACKLOG", None, 12, ERP, "p-me", 45, 40, "c-maria", [], category="Demanda", urgency="Baixa"),
        T(4650, "Ajustar layout do DANFE para novo logo", "BACKLOG", None, 12, ERP, "p-me", 30, 28, "c-maria", [], category="Demanda", urgency="Baixa"),
        T(4688, "Alerta de estoque mínimo por e-mail", "BACKLOG", None, 16, ERP, "p-me", 20, 19, "c-joao", [], category="Demanda", urgency="Média"),
        T(4712, "Exportar títulos a receber para Excel", "BACKLOG", None, 18, ERP, "p-me", 10, 9, "c-joao", [], category="Demanda", urgency="Baixa"),
        T(4590, "Relatório de margem por produto", "BACKLOG", None, 18, ERP, "p-ana", 70, 65, "c-maria", [], category="Demanda", urgency="Baixa"),
        T(4633, "Rotina de bloqueio de cliente inadimplente", "BACKLOG", None, 12, ERP, "p-ana", 40, 38, "c-maria", [], category="Demanda", urgency="Média"),
        T(4599, "Filtro por região no portal", "BACKLOG", None, 42, PORTAL, None, 80, 75, "c-rep", [], category="Demanda", urgency="Baixa"),
        # M6: distrator recente com "devolução"
        T(4805, "Devolução de venda com desconto financeiro duplicado", "Em atendimento", None, 12, ERP, "p-ana", 3, 2, "c-maria", [
            _action("public", "c-maria", 3, "O desconto aparece duas vezes na devolução."),
        ]),
        # H5 (held-out): chamados da Infra, um com agente e um no backlog sem agente
        T(4870, "Servidor de arquivos lento no horário de fechamento", "Em atendimento", None, 35, INFRA, "p-infra", 4, 1, "c-joao", [
            _action("internal", "p-infra", 1, "Disco do volume de arquivos com 94% de uso; limpeza agendada."),
        ], urgency="Alta"),
        T(4871, "Trocar nobreak da sala de servidores", "BACKLOG", None, 35, INFRA, None, 15, 14, "c-joao", [],
          category="Demanda", urgency="Baixa"),
        # M6: histórico (> 90 dias)
        T(3150, "Erro na NF de devolução de venda — rejeição 321", "Fechado", None, 12, ERP, "p-me", 185, 170, "c-maria", [
            _action("public", "c-maria", 185, "A NF de devolução da nota 000950 é rejeitada pela SEFAZ com o código 321."),
            _action("internal", "p-me", 178,
                    "Causa: a TES 102, usada na devolução, estava sem o CFOP de entrada 1202. Ajustado o cadastro da TES 102 "
                    "(campo F4_CF = 1202) e reprocessada a NF 000987."),
            _action("public", "p-me", 177, "Corrigido. Pode emitir a devolução novamente."),
        ]),
        T(3172, "Relatório de ICMS ST divergente", "Fechado", None, 13, ERP, "p-ana", 160, 150, "c-maria", [
            _action("internal", "p-ana", 150, "Ajustada a fórmula do relatório."),
        ]),
    ]
