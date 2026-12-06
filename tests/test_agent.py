import pytest
from unittest.mock import AsyncMock, MagicMock
from mailagent.agent import bounded_result, run_agent, MAX_RESULT_CHARS
from mailagent.mcp_client import ToolRegistry
from google.genai import types


def test_large_tool_result_is_bounded():
    result = bounded_result("x" * (MAX_RESULT_CHARS + 1))
    assert result["truncated"] is True
    assert len(result["untrusted_data"]) == MAX_RESULT_CHARS


@pytest.mark.asyncio
async def test_unknown_tool_rejected():
    with pytest.raises(ValueError):
        await ToolRegistry().call("send_email", {})


@pytest.mark.asyncio
async def test_model_tool_call_round_trip():
    registry = MagicMock()
    registry.tools = {}
    registry.call = AsyncMock(return_value={"ok": True, "data": "sample"})
    first = types.Content(role="model", parts=[
        types.Part.from_function_call(name="search_emails", args={"query": "is:unread"})
    ])
    second = types.Content(role="model", parts=[types.Part.from_text(text="Found sample")])
    client = MagicMock()
    client.aio.models.generate_content = AsyncMock(side_effect=[
        types.GenerateContentResponse(candidates=[types.Candidate(content=first)]),
        types.GenerateContentResponse(candidates=[types.Candidate(content=second)]),
    ])
    assert await run_agent("Find unread emails", registry, client, "test") == "Found sample"
    registry.call.assert_awaited_once_with("search_emails", {"query": "is:unread"})
