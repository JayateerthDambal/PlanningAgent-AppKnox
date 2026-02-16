import pytest
from app.plan_manager import PlanManager


def test_create_plan_basic():
    pm = PlanManager("conv-1")
    plan = pm.create(
        title="Build a rocket",
        steps=[
            {"title": "Design", "description": "Draw stuff"},
            {"title": "Build", "description": "Weld stuff"},
            {"title": "Launch", "description": "Go boom"},
        ],
    )
    assert plan.title == "Build a rocket"
    assert plan.version == 1
    assert len(plan.steps) == 3


def test_create_plan_persisted():
    pm = PlanManager("conv-persist")
    pm.create("Test Plan", [{"title": "Step 1", "description": ""}])
    current = pm.current()
    assert current is not None
    assert current.title == "Test Plan"


def test_create_plan_version_is_one():
    pm = PlanManager("conv-v1")
    plan = pm.create("Whatever", [{"title": "Do it", "description": ""}])
    assert plan.version == 1
