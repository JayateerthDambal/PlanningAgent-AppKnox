from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.schemas import SummaryResponse
from app.agent import PlanningAgent
from app.persistence import load_conversation_meta

router = APIRouter(prefix="/v1/conversations", tags=["summary"])


@router.get("/{conversation_id}/summary", response_model=SummaryResponse)
def executive_summary(conversation_id: str):
    """
    Generate an executive summary of the full conversation:
    original goal, key decisions, and the final plan state.
    """
    if not load_conversation_meta(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")

    agent = PlanningAgent(conversation_id=conversation_id)
    text = agent.executive_summary()
    return SummaryResponse(conversation_id=conversation_id, summary=text)
