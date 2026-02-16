from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel


# ---- Requests ----

class CreateConversationRequest(BaseModel):
    mode: str = "auto"  # auto | openai | rule


class ChatRequest(BaseModel):
    message: str


# ---- Responses ----

class PlanStepOut(BaseModel):
    id: str
    title: str
    description: str
    status: str


class PlanOut(BaseModel):
    id: str
    version: int
    title: str
    steps: list[PlanStepOut]
    created_at: str
    updated_at: str


class DiffOut(BaseModel):
    added: list[PlanStepOut]
    removed: list[PlanStepOut]
    modified: list[PlanStepOut]


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    timestamp: str


class ChatResponse(BaseModel):
    conversation_id: str
    reply: str
    plan: Optional[PlanOut] = None
    diff: Optional[DiffOut] = None
    questions: list[str] = []
    compressed: bool = False


class ConversationOut(BaseModel):
    conversation_id: str
    message_count: int
    compressed_summary: Optional[str]
    current_plan_id: Optional[str]
    messages: list[MessageOut]


class ConversationListItem(BaseModel):
    conversation_id: str
    current_plan_id: Optional[str]
    updated_at: str


class SummaryResponse(BaseModel):
    conversation_id: str
    summary: str


class ErrorResponse(BaseModel):
    detail: str
