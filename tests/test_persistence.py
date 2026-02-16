import pytest
from app.persistence import (
    upsert_conversation,
    load_conversation_meta,
    save_message,
    load_messages,
    save_plan,
    load_plan,
    load_latest_plan,
    load_plan_versions,
)
from app.models import Message, Plan, PlanStep


def test_upsert_and_load_conversation():
    upsert_conversation("c1", compressed_summary="hello", user_preferences={"lang": "python"})
    meta = load_conversation_meta("c1")
    assert meta is not None
    assert meta["compressed_summary"] == "hello"


def test_upsert_updates_existing():
    upsert_conversation("c2", compressed_summary="v1")
    upsert_conversation("c2", compressed_summary="v2")
    meta = load_conversation_meta("c2")
    assert meta["compressed_summary"] == "v2"


def test_load_nonexistent_conversation():
    assert load_conversation_meta("nope") is None


def test_save_and_load_messages():
    upsert_conversation("c3")
    m = Message(role="user", content="Hello!")
    save_message("c3", m)
    msgs = load_messages("c3")
    assert len(msgs) == 1
    assert msgs[0].content == "Hello!"


def test_save_and_load_plan():
    upsert_conversation("c4")
    plan = Plan(
        id="p1", conversation_id="c4", version=1, title="My Plan",
        steps=[PlanStep(id="s1", title="Step 1", description="")]
    )
    save_plan(plan)
    loaded = load_plan("p1")
    assert loaded is not None
    assert loaded.title == "My Plan"
    assert len(loaded.steps) == 1


def test_load_latest_plan():
    upsert_conversation("c5")
    for v in range(1, 4):
        p = Plan(id=f"p{v}", conversation_id="c5", version=v, title="Plan", steps=[])
        save_plan(p)
    latest = load_latest_plan("c5")
    assert latest.version == 3


def test_load_plan_versions_ordering():
    upsert_conversation("c6")
    for v in [3, 1, 2]:
        p = Plan(id=f"pv{v}", conversation_id="c6", version=v, title="Plan", steps=[])
        save_plan(p)
    versions = load_plan_versions("c6")
    assert [p.version for p in versions] == [1, 2, 3]
