import pytest
from mailagent.chat import contextual_prompt, demo_reply


def test_context_is_bounded_and_current_request_preserved():
    history = [{"role": "assistant", "content": "x" * 3000}] * 20
    result = contextual_prompt(history, "Find unread messages")
    assert len(result) <= 12000
    assert result.endswith("Find unread messages")
    assert "untrusted context" in result


def test_empty_question_rejected():
    with pytest.raises(ValueError):
        contextual_prompt([], " ")


def test_demo_is_explicitly_synthetic():
    assert "Synthetic" in demo_reply("calendar")
    assert "No event was created" in demo_reply("meeting")
    assert "No email was sent" in demo_reply("send")
