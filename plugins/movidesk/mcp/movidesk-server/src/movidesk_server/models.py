"""Modelos de saída das tools: viram o `outputSchema` e o `structuredContent` (TOOLS.md §2)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class ActionOut(BaseModel):
    action_id: int | None = None
    type: Literal["internal", "public"]
    author: str | None = None
    created_at: str | None = None
    text: str


class TicketOut(BaseModel):
    ticket_number: int
    protocol: str | None = None
    subject: str | None = None
    status: str | None = None
    justification: str | None = None
    base_status: str | None = None
    service_path: str | None = None
    category: str | None = None
    urgency: str | None = None
    owner: str | None = None
    requesters: list[str] = []
    created_at: str | None = None
    last_update: str | None = None
    days_since_update: int | None = None
    is_closed: bool = False
    in_history: bool = False
    actions: list[ActionOut] = []
    actions_total: int = 0
    # só em detailed
    created_by: str | None = None
    resolved_at: str | None = None
    closed_at: str | None = None


class TicketRow(BaseModel):
    ticket_number: int
    subject: str | None = None
    status: str | None = None
    justification: str | None = None
    service_path: str | None = None
    owner: str | None = None
    days_since_update: int | None = None
    # só em detailed
    category: str | None = None
    urgency: str | None = None
    created_at: str | None = None
    last_update: str | None = None


class SearchOut(BaseModel):
    count: int | str
    returned: int
    has_more: bool
    history_included: bool
    tickets: list[TicketRow]
    hint: str | None = None


class Change(BaseModel):
    field: str
    before: str | None
    after: str | None


class WriteActionOut(BaseModel):
    type: Literal["internal", "public"]
    text: str
    visible_to_requester: bool


class WriteOut(BaseModel):
    applied: bool
    ticket_number: int
    subject: str | None = None
    changes: list[Change] = []
    unchanged: list[str] = []
    action: WriteActionOut | None = None
    action_id: int | None = None
    warnings: list[str] = []
    expected_last_update: str | None = None
    next_step: str | None = None


class ErrorOut(BaseModel):
    code: str
    message: str
