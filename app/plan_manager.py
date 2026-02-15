from __future__ import annotations

import copy
import difflib
import json
import uuid
from datetime import datetime
from typing import Optional

from app.models import Plan, PlanDiff, PlanStep
from app.persistence import load_latest_plan, load_plan_versions, save_plan


class PlanManager:
    def __init__(self, conversation_id: str) -> None:
        self.conversation_id = conversation_id

    def create(self, title: str, steps: list[dict]) -> Plan:
        plan = Plan(
            id=str(uuid.uuid4()),
            conversation_id=self.conversation_id,
            version=1,
            title=title,
            steps=[PlanStep(**s) if isinstance(s, dict) else s for s in steps],
        )
        save_plan(plan)
        return plan

    def current(self) -> Optional[Plan]:
        return load_latest_plan(self.conversation_id)

    def update(self, new_steps: list[dict], title: Optional[str] = None) -> tuple[Plan, PlanDiff]:
        old = self.current()
        if old is None:
            raise ValueError("No existing plan to update")

        new_plan = Plan(
            id=str(uuid.uuid4()),
            conversation_id=self.conversation_id,
            version=old.version + 1,
            title=title or old.title,
            steps=[PlanStep(**s) if isinstance(s, dict) else copy.deepcopy(s) for s in new_steps],
            created_at=old.created_at,
            updated_at=datetime.utcnow(),
        )
        diff = self.compute_diff(old, new_plan)
        save_plan(new_plan)
        return new_plan, diff

    def versions(self) -> list[Plan]:
        return load_plan_versions(self.conversation_id)

    @staticmethod
    def compute_diff(old: Plan, new: Plan) -> PlanDiff:
        old_map = {s.id: s for s in old.steps}
        new_map = {s.id: s for s in new.steps}

        old_ids = [s.id for s in old.steps]
        new_ids = [s.id for s in new.steps]

        added_ids = set(new_ids) - set(old_ids)
        removed_ids = set(old_ids) - set(new_ids)
        common_ids = set(old_ids) & set(new_ids)

        added = [new_map[i] for i in new_ids if i in added_ids]
        removed = [old_map[i] for i in old_ids if i in removed_ids]
        modified = [
            new_map[i]
            for i in common_ids
            if old_map[i].model_dump() != new_map[i].model_dump()
        ]

        return PlanDiff(added=added, removed=removed, modified=modified)

    @staticmethod
    def render_diff_text(diff: PlanDiff) -> str:
        lines: list[str] = []
        for s in diff.added:
            lines.append(f"[+] {s.title}")
        for s in diff.removed:
            lines.append(f"[-] {s.title}")
        for s in diff.modified:
            lines.append(f"[~] {s.title}")
        return "\n".join(lines) if lines else "(no changes)"
