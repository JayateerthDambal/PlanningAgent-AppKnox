from __future__ import annotations

import json
import re
import uuid
from typing import Optional

from app.config import get_config
from app.models import ConversationState, Message, Plan, PlanDiff
from app.persistence import (
    load_conversation_meta,
    load_messages,
    save_message,
    upsert_conversation,
)
from app.tools import (
    PlanningTools,
    TOOL_SCHEMAS,
)


SYSTEM_PROMPT = """You are a helpful conversational planning assistant.

Your job is to help users create and iteratively refine structured project plans through natural dialogue.

You have access to tools. Use them — don't just talk about doing things:
- When a goal is vague or missing details, call `ask_clarification` before doing anything else.
- When the user has a clear goal and no plan exists, call `create_plan`.
- When the user wants to change the plan, call `update_plan` with the COMPLETE updated step list.
- When asked for a summary or recap, call `summarize_plan` or `summarize_conversation`.

After tool calls, respond in a friendly, concise, conversational tone. Always tell the user what you just did and invite further feedback.
"""


# ---- Response container ----

class AgentResponse:
    def __init__(
        self,
        text: str,
        plan: Optional[Plan] = None,
        diff: Optional[PlanDiff] = None,
        questions: Optional[list[str]] = None,
        compressed: bool = False,
    ) -> None:
        self.text = text
        self.plan = plan
        self.diff = diff
        self.questions = questions or []
        self.compressed = compressed


# ---- OpenAI tool-calling agent ----

class OpenAIPlannerLLM:

    MAX_TOOL_ROUNDS = 5  # safety ceiling so we don't loop forever

    def __init__(self) -> None:
        from app.llm_client import build_openai_client
        self._client = build_openai_client()
        self._cfg = get_config().llm

    def run(
        self,
        state: ConversationState,
        tools: PlanningTools,
    ) -> AgentResponse:
        current = tools.current_plan()
        messages = self._build_context(state, current)

        final_plan: Optional[Plan] = None
        final_diff: Optional[PlanDiff] = None
        final_questions: list[str] = []

        for _ in range(self.MAX_TOOL_ROUNDS):
            response = self._client.chat.completions.create(
                model=self._cfg.model,
                temperature=self._cfg.temperature,
                tools=TOOL_SCHEMAS,  # type: ignore[arg-type]
                tool_choice="auto",
                messages=messages,  # type: ignore[arg-type]
            )

            msg = response.choices[0].message
            finish = response.choices[0].finish_reason

            # Append the assistant turn (may include tool_calls) to local context
            messages.append(msg.model_dump(exclude_none=True))

            if finish == "stop" or not msg.tool_calls:
                # LLM is done — return final text
                return AgentResponse(
                    text=msg.content or "",
                    plan=final_plan,
                    diff=final_diff,
                    questions=final_questions,
                )

            for tc in msg.tool_calls:
                tool_name = tc.function.name
                raw_args = json.loads(tc.function.arguments or "{}")

                try:
                    result, plan, diff = tools.execute(tool_name, raw_args)
                except Exception as exc:
                    result = {"error": str(exc)}
                    plan, diff = None, None

                if plan:
                    final_plan = plan
                if diff:
                    final_diff = diff
                if tool_name == "ask_clarification":
                    final_questions = result.get("questions", [])

                # Feed the result back so the LLM can reason over it
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "content": json.dumps(result, default=str),
                })

        # Fell through MAX_TOOL_ROUNDS — ask LLM for a plain wrap-up
        messages.append({"role": "user", "content": "Please summarize what you just did."})
        wrap = self._client.chat.completions.create(
            model=self._cfg.model,
            temperature=self._cfg.temperature,
            messages=messages,  # type: ignore[arg-type]
        )
        return AgentResponse(
            text=wrap.choices[0].message.content or "",
            plan=final_plan,
            diff=final_diff,
            questions=final_questions,
        )

    def _build_context(self, state: ConversationState, current: Optional[Plan]) -> list[dict]:
        ctx: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]

        if state.compressed_summary:
            ctx.append({
                "role": "system",
                "content": f"[Summary of earlier conversation]:\n{state.compressed_summary}",
            })

        if current:
            plan_json = json.dumps(
                {
                    "title": current.title,
                    "version": current.version,
                    "steps": [
                        {"id": s.id, "title": s.title, "description": s.description}
                        for s in current.steps
                    ],
                },
                indent=2,
            )
            ctx.append({
                "role": "system",
                "content": f"Current plan (do not recreate — only update if the user requests changes):\n{plan_json}",
            })

        for msg in state.messages:
            if msg.role in ("user", "assistant"):
                ctx.append({"role": msg.role, "content": msg.content})

        return ctx


class RuleBasedPlannerLLM:

    _EDIT_KW = ("add", "remove", "delete", "update", "change", "insert", "modify", "rename")
    _SUMMARY_KW = ("summary", "summarize", "overview", "recap")

    def run(self, state: ConversationState, tools: PlanningTools) -> AgentResponse:
        user_input = state.messages[-1].content if state.messages else ""
        lower = user_input.lower().strip()

        if "restart" in lower or "start over" in lower:
            state.current_plan_id = None
            return AgentResponse(text="Sure, let's start fresh! What would you like to plan?")

        current = tools.current_plan()

        if current is None:
            if len(user_input.strip()) < 20 or len(user_input.split()) < 4:
                questions = [
                    "What is the main goal you want to achieve?",
                    "Do you have a timeline or deadline in mind?",
                    "Are there any constraints or preferences I should know about?",
                ]
                q_text = "\n".join(f"- {q}" for q in questions)
                return AgentResponse(
                    text=f"I'd love to help! Could you clarify a few things?\n{q_text}",
                    questions=questions,
                )
            return self._create(user_input, tools)

        if any(kw in lower for kw in self._SUMMARY_KW):
            return self._summarize(current)

        if any(kw in lower for kw in self._EDIT_KW):
            return self._edit(user_input, current, tools)

        return AgentResponse(
            text="I already have a plan. Want to edit it? (e.g. 'add a step for X') or type 'restart' to start over."
        )

    def _create(self, user_input: str, tools: PlanningTools) -> AgentResponse:
        title = user_input.strip().rstrip(".!?")[:60]
        steps = self._generic_steps(user_input)
        result, plan, _ = tools.execute("create_plan", {"title": title, "steps": steps})
        reply = (
            f"Here's a plan for you:\n\n**{plan.title}**\n"
            + "\n".join(f"{i}. {s.title}" for i, s in enumerate(plan.steps, 1))
            + "\n\nDoes this look right? Feel free to ask me to adjust anything."
        )
        return AgentResponse(text=reply, plan=plan)

    def _edit(self, user_input: str, current: Plan, tools: PlanningTools) -> AgentResponse:
        lower = user_input.lower()
        new_steps = [s.model_dump() for s in current.steps]

        if any(kw in lower for kw in ("remove", "delete")):
            for i, step in enumerate(current.steps):
                if any(word in lower for word in step.title.lower().split()):
                    new_steps.pop(i)
                    break
        elif "add" in lower or "insert" in lower:
            match = re.search(r"(?:add|insert)\s+(?:a\s+)?(?:step\s+for\s+)?(.+)", lower)
            new_title = match.group(1).strip().capitalize() if match else "New step"
            new_steps.append({"title": new_title, "description": ""})
        else:
            new_steps.append({"title": user_input.capitalize(), "description": ""})

        result, plan, diff = tools.execute("update_plan", {"steps": new_steps, "change_reason": user_input})
        reply = (
            f"Done! Updated plan (v{plan.version}):\n\n**{plan.title}**\n"
            + "\n".join(f"{i}. {s.title}" for i, s in enumerate(plan.steps, 1))
        )
        return AgentResponse(text=reply, plan=plan, diff=diff)

    def _summarize(self, plan: Plan) -> AgentResponse:
        lines = [f"**{plan.title}** (v{plan.version})", ""]
        for i, s in enumerate(plan.steps, 1):
            lines.append(f"  {i}. {s.title}")
        text = "\n".join(lines)
        return AgentResponse(text=text, plan=plan)

    def _generic_steps(self, goal: str) -> list[dict]:
        lower = goal.lower()
        if "website" in lower or "web" in lower:
            return [
                {"title": "Define requirements and scope", "description": ""},
                {"title": "Choose tech stack and hosting", "description": ""},
                {"title": "Design wireframes and UI", "description": ""},
                {"title": "Develop core features", "description": ""},
                {"title": "Test and QA", "description": ""},
                {"title": "Deploy and launch", "description": ""},
            ]
        if "app" in lower or "mobile" in lower:
            return [
                {"title": "Define app requirements", "description": ""},
                {"title": "Design UI/UX", "description": ""},
                {"title": "Set up development environment", "description": ""},
                {"title": "Build core features", "description": ""},
                {"title": "Testing", "description": ""},
                {"title": "App store submission", "description": ""},
            ]
        return [
            {"title": "Research and planning", "description": ""},
            {"title": "Define requirements", "description": ""},
            {"title": "Execute core work", "description": ""},
            {"title": "Review and iterate", "description": ""},
            {"title": "Finalize and deliver", "description": ""},
        ]


# ---- PlanningAgent: owns state, wires everything together ----

class PlanningAgent:
    def __init__(
        self,
        conversation_id: Optional[str] = None,
        mode: str = "auto",
    ) -> None:
        self._state = self._load_or_create_state(conversation_id)
        self._tools = PlanningTools(self._state)
        self._llm = self._pick_llm(mode)
        from app.compression import ContextCompressor
        self._compressor = ContextCompressor()

    @property
    def conversation_id(self) -> str:
        return self._state.conversation_id

    @property
    def state(self) -> ConversationState:
        return self._state

    def chat(self, user_input: str) -> AgentResponse:
        user_msg = Message(role="user", content=user_input)
        self._state.messages.append(user_msg)
        save_message(self._state.conversation_id, user_msg)

        compressed = self._compressor.maybe_compress(self._state)

        response = self._llm.run(self._state, self._tools)
        response.compressed = compressed

        assistant_msg = Message(role="assistant", content=response.text)
        self._state.messages.append(assistant_msg)
        save_message(self._state.conversation_id, assistant_msg)

        upsert_conversation(
            self._state.conversation_id,
            compressed_summary=self._state.compressed_summary,
            user_preferences=self._state.user_preferences,
            current_plan_id=self._state.current_plan_id,
        )
        return response

    def executive_summary(self) -> str:
        if not self._state.messages:
            return "No conversation to summarize yet."
        plan = self._tools.current_plan()
        plan_text = ""
        if plan:
            plan_text = f"\nFinal plan: '{plan.title}' ({len(plan.steps)} steps, v{plan.version})"
        history_text = "\n".join(
            f"{m.role.upper()}: {m.content[:200]}" for m in self._state.messages[-20:]
        )
        prompt = (
            f"Summarize this planning conversation in 3-5 sentences covering: "
            f"the original goal, key decisions made, and the final outcome.{plan_text}\n\n{history_text}"
        )
        if isinstance(self._llm, OpenAIPlannerLLM):
            try:
                resp = self._llm._client.chat.completions.create(
                    model=self._llm._cfg.model,
                    temperature=0.3,
                    messages=[{"role": "user", "content": prompt}],
                )
                return resp.choices[0].message.content or ""
            except Exception:
                pass
        lines = [f"Conversation with {len(self._state.messages)} turns."]
        if plan:
            lines.append(f"Final plan: '{plan.title}' with {len(plan.steps)} steps (v{plan.version}).")
            lines.append("Steps: " + "; ".join(s.title for s in plan.steps))
        return " ".join(lines)

    def _load_or_create_state(self, conversation_id: Optional[str]) -> ConversationState:
        if conversation_id:
            meta = load_conversation_meta(conversation_id)
            if meta:
                messages = load_messages(conversation_id)
                return ConversationState(
                    conversation_id=conversation_id,
                    messages=messages,
                    compressed_summary=meta.get("compressed_summary"),
                    user_preferences=json.loads(meta.get("user_preferences") or "{}"),
                    current_plan_id=meta.get("current_plan_id"),
                )
        new_id = conversation_id or str(uuid.uuid4())
        state = ConversationState(conversation_id=new_id)
        upsert_conversation(new_id)
        return state

    def _pick_llm(self, mode: str) -> OpenAIPlannerLLM | RuleBasedPlannerLLM:
        cfg = get_config().llm
        if mode == "rule":
            return RuleBasedPlannerLLM()
        if mode == "openai" or (mode == "auto" and cfg.api_key):
            try:
                return OpenAIPlannerLLM()
            except Exception:
                pass
        return RuleBasedPlannerLLM()
