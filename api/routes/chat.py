from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.schemas import ChatRequest, ChatResponse, DiffOut, PlanOut, PlanStepOut
from app.agent import PlanningAgent
from app.models import Plan, PlanDiff
from app.persistence import load_conversation_meta

router = APIRouter(prefix="/v1/chat", tags=["chat"])


@router.post("/{conversation_id}", response_model=ChatResponse)
def chat(conversation_id: str, body: ChatRequest):
    """
    Send a message in an existing conversation.
    The agent will autonomously decide whether to ask clarifying questions,
    create a plan, update it, or summarize — and return a structured response.
    """
    if not load_conversation_meta(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found. Create one first via POST /v1/conversations")

    agent = PlanningAgent(conversation_id=conversation_id)
    response = agent.chat(body.message)

    return ChatResponse(
        conversation_id=conversation_id,
        reply=response.text,
        plan=_plan_out(response.plan) if response.plan else None,
        diff=_diff_out(response.diff) if response.diff else None,
        questions=response.questions,
        compressed=response.compressed,
    )


def _plan_out(plan: Plan) -> PlanOut:
    return PlanOut(
        id=plan.id,
        version=plan.version,
        title=plan.title,
        steps=[
            PlanStepOut(id=s.id, title=s.title, description=s.description, status=s.status)
            for s in plan.steps
        ],
        created_at=plan.created_at.isoformat(),
        updated_at=plan.updated_at.isoformat(),
    )


def _diff_out(diff: PlanDiff) -> DiffOut:
    def steps(lst):
        return [PlanStepOut(id=s.id, title=s.title, description=s.description, status=s.status) for s in lst]
    return DiffOut(added=steps(diff.added), removed=steps(diff.removed), modified=steps(diff.modified))
