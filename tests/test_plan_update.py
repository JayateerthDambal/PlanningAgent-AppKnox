import pytest
from app.plan_manager import PlanManager


def _pm(cid="upd-conv"):
    pm = PlanManager(cid)
    pm.create("Original", [
        {"title": "Alpha", "description": ""},
        {"title": "Beta", "description": ""},
    ])
    return pm


def test_update_increments_version():
    pm = _pm("upd-1")
    original = pm.current()
    new_steps = [s.model_dump() for s in original.steps] + [{"title": "Gamma", "description": ""}]
    updated, _ = pm.update(new_steps)
    assert updated.version == 2


def test_update_no_plan_raises():
    pm = PlanManager("upd-empty")
    with pytest.raises(ValueError):
        pm.update([{"title": "Oops", "description": ""}])


def test_multiple_updates_increment_sequentially():
    pm = _pm("upd-seq")
    for i in range(3):
        steps = [{"title": f"Step {j}", "description": ""} for j in range(i + 2)]
        pm.update(steps)
    assert pm.current().version == 4


def test_versions_list_grows():
    pm = _pm("upd-versions")
    pm.update([{"title": "Only step", "description": ""}])
    pm.update([{"title": "Only step", "description": ""}, {"title": "Another", "description": ""}])
    assert len(pm.versions()) == 3
