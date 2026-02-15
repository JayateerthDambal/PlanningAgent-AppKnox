from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


def _uid() -> str:
    return str(uuid.uuid4())


class Message(BaseModel):
    id: str = Field(default_factory=_uid)
    role: Literal["user", "assistant", "system", "tool"]
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PlanStep(BaseModel):
    id: str = Field(default_factory=_uid)
    title: str
    description: str = ""
    status: Literal["active", "updated", "removed"] = "active"


class Plan(BaseModel):
    id: str = Field(default_factory=_uid)
    conversation_id: str
    version: int = 1
    title: str
    steps: list[PlanStep] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class PlanDiff(BaseModel):
    added: list[PlanStep] = Field(default_factory=list)
    removed: list[PlanStep] = Field(default_factory=list)
    modified: list[PlanStep] = Field(default_factory=list)

    def is_empty(self) -> bool:
        return not (self.added or self.removed or self.modified)


class ConversationState(BaseModel):
    conversation_id: str = Field(default_factory=_uid)
    messages: list[Message] = Field(default_factory=list)
    compressed_summary: Optional[str] = None
    user_preferences: dict[str, Any] = Field(default_factory=dict)
    current_plan_id: Optional[str] = None
    token_estimate: int = 0
