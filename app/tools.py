from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Literal, Optional

from pydantic import BaseModel

from app.models import Plan, PlanDiff, PlanStep
from app.plan_manager import PlanManager

if TYPE_CHECKING:
    from app.models import ConversationState


# ---- Pydantic input schemas (validate everything the LLM sends us) ----

class AskClarificationInput(BaseModel):
    questions: list[str]


class CreatePlanInput(BaseModel):
    title: str
    steps: list[dict]
    goal: str = ""
    constraints: str = ""


class UpdatePlanInput(BaseModel):
    steps: list[dict]
    title: Optional[str] = None
    change_reason: str = ""


class SummarizeInput(BaseModel):
    summary_type: Literal["plan", "changes", "conversation"]


# ---- Tool results ----

class ClarificationResult(BaseModel):
    questions: list[str]


class PlanResult(BaseModel):
    plan: Plan
    summary: str = ""


class UpdateResult(BaseModel):
    plan: Plan
    diff: PlanDiff
    summary: str = ""


# ---- OpenAI tool schemas — this is what makes it an actual agent ----
# The LLM reads these and decides on its own what to call and when.

# This is also how MCP Protocol layer works. 

TOOL_SCHEMAS: list[dict] = [
    {
        "type": "function",
        "function": {
            "name": "ask_clarification",
            "description": (
                "Ask the user clarifying questions when their request is ambiguous or lacks "
                "enough detail to create a useful plan. Call this before creating a plan if "
                "the goal is unclear."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "questions": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "A list of specific questions to ask the user.",
                    }
                },
                "required": ["questions"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_plan",
            "description": (
                "Create a new structured plan from the user's goal. Call this when the user "
                "has a clear enough goal and no plan exists yet."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "A concise title for the plan.",
                    },
                    "goal": {
                        "type": "string",
                        "description": "The user's stated goal in one sentence.",
                    },
                    "constraints": {
                        "type": "string",
                        "description": "Any constraints or preferences the user mentioned.",
                    },
                    "steps": {
                        "type": "array",
                        "description": "Ordered list of steps to achieve the goal.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "description": {"type": "string"},
                            },
                            "required": ["title"],
                        },
                    },
                },
                "required": ["title", "steps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_plan",
            "description": (
                "Update the current plan based on user feedback. Always include the full "
                "updated step list — not just the changed steps. Call this when the user "
                "wants to add, remove, reorder, or modify steps."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Updated plan title, if it changed.",
                    },
                    "change_reason": {
                        "type": "string",
                        "description": "Brief description of what changed and why.",
                    },
                    "steps": {
                        "type": "array",
                        "description": "The complete updated step list.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "title": {"type": "string"},
                                "description": {"type": "string"},
                            },
                            "required": ["title"],
                        },
                    },
                },
                "required": ["steps"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_plan",
            "description": (
                "Generate a high-level summary of the current plan. Call this when the user "
                "asks for a summary, overview, or recap of the plan."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_conversation",
            "description": (
                "Generate an executive summary of the entire conversation: original goal, "
                "key decisions, iterations made, and the final plan. Call this when the user "
                "asks for an overall summary of what was discussed."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


# ---- PlanningTools: executes tool calls, updates state ----

class PlanningTools:
    def __init__(self, state: "ConversationState") -> None:
        self._state = state
        self._pm = PlanManager(state.conversation_id)

    def execute(self, tool_name: str, raw_args: dict) -> tuple[Any, Optional[Plan], Optional[PlanDiff]]:
        """
        Dispatch a tool call from the LLM. Returns (result_for_llm, plan, diff).
        result_for_llm is serialized back to the LLM as the tool response.
        """
        if tool_name == "ask_clarification":
            inp = AskClarificationInput.model_validate(raw_args)
            result = self._ask_clarification(inp)
            return result.model_dump(), None, None

        if tool_name == "create_plan":
            inp = CreatePlanInput.model_validate(raw_args)
            result = self._create_plan(inp)
            return result.model_dump(mode="json"), result.plan, None

        if tool_name == "update_plan":
            inp = UpdatePlanInput.model_validate(raw_args)
            result = self._update_plan(inp)
            return result.model_dump(mode="json"), result.plan, result.diff

        if tool_name == "summarize_plan":
            return self._summarize_plan(), self._pm.current(), None

        if tool_name == "summarize_conversation":
            return self._summarize_conversation(), None, None

        raise ValueError(f"Unknown tool: {tool_name}")

    # ---- private executors ----

    def _ask_clarification(self, inp: AskClarificationInput) -> ClarificationResult:
        return ClarificationResult(questions=inp.questions)

    def _create_plan(self, inp: CreatePlanInput) -> PlanResult:
        steps = [
            {**s, "description": s.get("description", "")}
            if isinstance(s, dict) else {"title": s, "description": ""}
            for s in inp.steps
        ]
        plan = self._pm.create(title=inp.title, steps=steps)
        self._state.current_plan_id = plan.id
        return PlanResult(plan=plan, summary=f"Created '{plan.title}' with {len(plan.steps)} steps.")

    def _update_plan(self, inp: UpdatePlanInput) -> UpdateResult:
        steps = [
            {**s, "description": s.get("description", "")}
            if isinstance(s, dict) else {"title": s, "description": ""}
            for s in inp.steps
        ]
        plan, diff = self._pm.update(new_steps=steps, title=inp.title)
        self._state.current_plan_id = plan.id
        change_lines = PlanManager.render_diff_text(diff)
        summary = f"Updated to v{plan.version}. Changes:\n{change_lines}"
        return UpdateResult(plan=plan, diff=diff, summary=summary)

    def _summarize_plan(self) -> dict:
        plan = self._pm.current()
        if not plan:
            return {"summary": "No plan exists yet."}
        steps_text = "\n".join(f"{i}. {s.title}" for i, s in enumerate(plan.steps, 1))
        return {
            "title": plan.title,
            "version": plan.version,
            "step_count": len(plan.steps),
            "steps": steps_text,
        }

    def _summarize_conversation(self) -> dict:
        msgs = self._state.messages
        plan = self._pm.current()
        return {
            "total_turns": len(msgs),
            "current_plan": plan.title if plan else "None",
            "plan_version": plan.version if plan else 0,
            "compressed_summary": self._state.compressed_summary or "None",
        }

    # ---- read-only helpers used by the CLI ----

    def current_plan(self) -> Optional[Plan]:
        return self._pm.current()

    def plan_versions(self) -> list[Plan]:
        return self._pm.versions()
