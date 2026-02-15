from __future__ import annotations

from app.config import get_config
from app.models import ConversationState, Message


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _state_token_count(state: ConversationState) -> int:
    total = 0
    if state.compressed_summary:
        total += _estimate_tokens(state.compressed_summary)
    for msg in state.messages:
        total += _estimate_tokens(msg.content) + 4  # role overhead
    return total


class ContextCompressor:

    def __init__(self) -> None:
        self._cfg = get_config()

    def maybe_compress(self, state: ConversationState) -> bool:
        threshold = int(self._cfg.token_limit * self._cfg.compression_threshold)
        current_tokens = _state_token_count(state)
        state.token_estimate = current_tokens

        if current_tokens < threshold:
            return False

        self._compress(state)
        state.token_estimate = _state_token_count(state)
        return True

    def _compress(self, state: ConversationState) -> None:
        window = self._cfg.recent_message_window
        messages = state.messages

        if len(messages) <= window:
            # Nothing old enough to compress — skip
            return

        old_messages = messages[:-window]
        recent_messages = messages[-window:]

        # Build a text blob from the old messages for summarization
        old_text = "\n".join(
            f"{m.role.upper()}: {m.content}" for m in old_messages
        )

        summary_text = self._summarize_old_messages(old_text, state)

        # Merge with any existing compressed summary
        if state.compressed_summary:
            summary_text = f"{state.compressed_summary}\n\n{summary_text}"

        state.compressed_summary = summary_text
        state.messages = recent_messages

    def _summarize_old_messages(self, old_text: str, state: ConversationState) -> str:
        try:
            from app.llm_client import build_openai_client
            from app.config import get_config as cfg
            client = build_openai_client()
            model = cfg().llm.model
            prompt = (
                "Summarize the following conversation segment. "
                "Preserve: the user's goal, any constraints mentioned, important decisions, "
                "and the state of the plan at this point.\n\n"
                f"{old_text}"
            )
            resp = client.chat.completions.create(
                model=model,
                temperature=0.1,
                messages=[{"role": "user", "content": prompt}],
            )
            return resp.choices[0].message.content or _extractive_summary(old_text)
        except Exception:
            return _extractive_summary(old_text)


def _extractive_summary(text: str) -> str:
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if line and (line.startswith("USER:") or line.startswith("ASSISTANT:")):
            first_sentence = line.split(".")[0][:120]
            lines.append(first_sentence)
    return "[Summary of earlier conversation]:\n" + "\n".join(lines[:10])
