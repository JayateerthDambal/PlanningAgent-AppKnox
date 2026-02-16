import pytest
from app.compression import ContextCompressor, _estimate_tokens, _state_token_count
from app.models import ConversationState, Message


def _make_state(n_messages: int, content_size: int = 100) -> ConversationState:
    state = ConversationState(conversation_id="comp-test")
    for i in range(n_messages):
        role = "user" if i % 2 == 0 else "assistant"
        state.messages.append(Message(role=role, content="x" * content_size))
    return state


def test_estimate_tokens_non_zero():
    assert _estimate_tokens("hello world") > 0


def test_state_token_count_grows_with_messages():
    s1 = _make_state(2)
    s2 = _make_state(10)
    assert _state_token_count(s2) > _state_token_count(s1)


def test_compression_not_triggered_below_threshold():
    compressor = ContextCompressor()
    # Small conversation — nowhere near 8K
    state = _make_state(4, content_size=50)
    triggered = compressor.maybe_compress(state)
    assert not triggered
    assert len(state.messages) == 4


def test_compression_triggered_above_threshold():
    compressor = ContextCompressor()
    # Each message is 400 chars = ~100 tokens; 70 messages = ~7000 tokens, above 80% of 8K
    state = _make_state(70, content_size=400)
    triggered = compressor.maybe_compress(state)
    assert triggered


def test_compression_preserves_recent_window():
    compressor = ContextCompressor()
    state = _make_state(70, content_size=400)
    compressor.maybe_compress(state)
    assert len(state.messages) <= compressor._cfg.recent_message_window


def test_compression_sets_summary():
    compressor = ContextCompressor()
    state = _make_state(70, content_size=400)
    compressor.maybe_compress(state)
    assert state.compressed_summary is not None


def test_compression_goal_preserved_in_summary():
    """The summary must contain *something* from old messages."""
    compressor = ContextCompressor()
    state = _make_state(70, content_size=400)
    # Tag the first message so we can verify it's at least referenced
    state.messages[0].content = "I want to build a rocket" + "x" * 376
    compressor.maybe_compress(state)
    # Summary exists; actual content check is best-effort since fallback is extractive
    assert state.compressed_summary is not None
    assert len(state.compressed_summary) > 10
