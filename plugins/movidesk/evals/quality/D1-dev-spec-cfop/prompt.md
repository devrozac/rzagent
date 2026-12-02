---
description: 'Spec de dev a partir de chamado completo (CFOP).'
tags: [quality, spec, fase1]
max_turns: 15
allowed_tools: [Read, Glob, Grep, Skill]
---

Transforma este chamado do Movidesk numa tarefa para o time de desenvolvimento:

Ticket 4821 — Assunto: Nota saindo com CFOP errado
Serviço: 1 - Sistemas > Protheus - Módulos > FATURAMENTO
Solicitante: Paula (Faturamento)
Descrição: As notas para clientes do Paraná estão saindo com CFOP 5102. Deveria ser 6102. Começou depois da atualização de sábado. Exemplo: pedido 001234, NF 45678.
Ação interna (Lucas, ontem): Reproduzido em homologação. Parece vir do gatilho do C6_CF.
