import pytest
from app.agent import PlanningAgent


def _agent():
    return PlanningAgent(mode="rule")


def test_agent_asks_clarification_on_short_input():
    agent = _agent()
    resp = agent.chat("hi")
    assert resp.questions or "clarif" in resp.text.lower()


def test_agent_creates_plan_on_clear_input():
    agent = _agent()
    resp = agent.chat("I want to build an e-commerce website for selling books online")
    assert resp.plan is not None


def test_agent_updates_plan_after_edit():
    agent = _agent()
    agent.chat("I want to build an e-commerce website for selling books online")
    resp = agent.chat("Add a step for inventory management")
    assert resp.plan is not None
    titles = [s.title.lower() for s in resp.plan.steps]
    assert any("inventory" in t for t in titles)


def test_agent_plan_version_increments_on_edit():
    agent = _agent()
    agent.chat("I need a plan to launch a mobile app for food delivery")
    before = agent._tools.current_plan().version
    agent.chat("Add a step for user testing")
    after = agent._tools.current_plan().version
    assert after == before + 1


def test_agent_summary_command():
    agent = _agent()
    agent.chat("I want to plan a blog website launch")
    resp = agent.chat("Summarize the plan")
    assert resp.plan is not None or len(resp.text) > 10


def test_agent_restart_clears_plan():
    agent = _agent()
    agent.chat("I want to build a website for my portfolio")
    assert agent._tools.current_plan() is not None
    resp = agent.chat("restart")
    assert "fresh" in resp.text.lower() or agent.state.current_plan_id is None


def test_agent_10_turns():
    """Make sure context stays intact across 10+ turns without crashing."""
    agent = _agent()
    agent.chat("I want to build an online bookstore")
    for i in range(10):
        resp = agent.chat(f"Add step for phase {i + 1}")
        assert resp is not None
    assert len(agent.state.messages) >= 10


def test_executive_summary_no_plan():
    agent = _agent()
    summary = agent.executive_summary()
    assert isinstance(summary, str)


def test_executive_summary_with_plan():
    agent = _agent()
    agent.chat("I want to build a recipe website")
    summary = agent.executive_summary()
    assert len(summary) > 20
