import pytest
from app.plan_manager import PlanManager
from app.models import Plan, PlanStep


def _plan_with(steps, cid="diff-conv", version=1):
    return Plan(
        id=f"plan-{version}",
        conversation_id=cid,
        version=version,
        title="Test",
        steps=[PlanStep(id=f"s{i}", title=t, description="") for i, t in enumerate(steps)],
    )


def test_diff_added_step():
    old = _plan_with(["Alpha", "Beta"])
    new_steps = old.steps + [PlanStep(id="s99", title="Gamma", description="")]
    new = Plan(**{**old.model_dump(), "version": 2, "steps": new_steps})
    diff = PlanManager.compute_diff(old, new)
    assert len(diff.added) == 1
    assert diff.added[0].title == "Gamma"
    assert not diff.removed
    assert not diff.modified


def test_diff_removed_step():
    old = _plan_with(["Alpha", "Beta", "Gamma"])
    new = Plan(**{**old.model_dump(), "version": 2, "steps": old.steps[:2]})
    diff = PlanManager.compute_diff(old, new)
    assert len(diff.removed) == 1
    assert diff.removed[0].title == "Gamma"


def test_diff_modified_step():
    old = _plan_with(["Alpha"])
    modified = PlanStep(id=old.steps[0].id, title="Alpha (revised)", description="new desc")
    new = Plan(**{**old.model_dump(), "version": 2, "steps": [modified]})
    diff = PlanManager.compute_diff(old, new)
    assert len(diff.modified) == 1
    assert diff.modified[0].title == "Alpha (revised)"


def test_diff_no_changes():
    old = _plan_with(["Alpha", "Beta"])
    new = Plan(**{**old.model_dump(), "version": 2})
    diff = PlanManager.compute_diff(old, new)
    assert diff.is_empty()


def test_diff_render_text():
    old = _plan_with(["Alpha"])
    new_step = PlanStep(id="s99", title="Gamma", description="")
    new = Plan(**{**old.model_dump(), "version": 2, "steps": old.steps + [new_step]})
    diff = PlanManager.compute_diff(old, new)
    text = PlanManager.render_diff_text(diff)
    assert "[+] Gamma" in text
