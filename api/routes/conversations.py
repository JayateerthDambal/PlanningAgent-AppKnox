from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.schemas import (
    ConversationListItem,
    ConversationOut,
    CreateConversationRequest,
    MessageOut,
)
from app.agent import PlanningAgent
from app.persistence import list_conversations, load_conversation_meta, load_messages

router = APIRouter(prefix="/v1/conversations", tags=["conversations"])


@router.post("", response_model=ConversationOut, status_code=201)
def create_conversation(body: CreateConversationRequest):
    """Start a fresh conversation. Returns the conversation ID you'll use for all subsequent calls."""
    agent = PlanningAgent(mode=body.mode)
    return _conversation_out(agent.conversation_id)


@router.get("", response_model=list[ConversationListItem])
def list_all_conversations():
    """List every saved conversation, newest first."""
    rows = list_conversations()
    return [
        ConversationListItem(
            conversation_id=r["id"],
            current_plan_id=r.get("current_plan_id"),
            updated_at=r["updated_at"],
        )
        for r in rows
    ]


@router.get("/{conversation_id}", response_model=ConversationOut)
def get_conversation(conversation_id: str):
    """Fetch full conversation state: messages + metadata."""
    meta = load_conversation_meta(conversation_id)
    if not meta:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return _conversation_out(conversation_id)


def _conversation_out(conversation_id: str) -> ConversationOut:
    meta = load_conversation_meta(conversation_id) or {}
    messages = load_messages(conversation_id)
    return ConversationOut(
        conversation_id=conversation_id,
        message_count=len(messages),
        compressed_summary=meta.get("compressed_summary"),
        current_plan_id=meta.get("current_plan_id"),
        messages=[
            MessageOut(
                id=m.id,
                role=m.role,
                content=m.content,
                timestamp=m.timestamp.isoformat(),
            )
            for m in messages
        ],
    )
