from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api.schemas import DiffOut, PlanOut, PlanStepOut
from app.models import Plan, PlanDiff
from app.persistence import load_conversation_meta, load_plan, load_plan_versions, load_latest_plan
from app.plan_manager import PlanManager

router = APIRouter(prefix="/v1/conversations", tags=["plans"])


@router.get("/{conversation_id}/plan", response_model=PlanOut)
def get_current_plan(conversation_id: str):
    """Return the latest version of the plan for this conversation."""
    _require_conversation(conversation_id)
    plan = load_latest_plan(conversation_id)
    if not plan:
        raise HTTPException(status_code=404, detail="No plan created yet in this conversation")
    return _plan_out(plan)


@router.get("/{conversation_id}/plan/versions", response_model=list[PlanOut])
def get_plan_versions(conversation_id: str):
    """Return every immutable version of the plan, oldest first."""
    _require_conversation(conversation_id)
    versions = load_plan_versions(conversation_id)
    if not versions:
        raise HTTPException(status_code=404, detail="No plan versions found")
    return [_plan_out(p) for p in versions]


@router.get("/{conversation_id}/plan/diff/{version_a}/{version_b}", response_model=DiffOut)
def get_plan_diff(conversation_id: str, version_a: int, version_b: int):
    """
    Compute the diff between two plan versions.
    version_a is the base, version_b is the target — so added/removed is from a→b perspective.
    """
    _require_conversation(conversation_id)
    versions = load_plan_versions(conversation_id)
    by_version = {p.version: p for p in versions}

    if version_a not in by_version:
        raise HTTPException(status_code=404, detail=f"Version {version_a} not found")
    if version_b not in by_version:
        raise HTTPException(status_code=404, detail=f"Version {version_b} not found")

    diff = PlanManager.compute_diff(by_version[version_a], by_version[version_b])
    return _diff_out(diff)


def _require_conversation(conversation_id: str) -> None:
    if not load_conversation_meta(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")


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
