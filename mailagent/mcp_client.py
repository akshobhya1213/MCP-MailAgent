"""Discover and invoke allowlisted tools through actual MCP stdio sessions."""
import asyncio
import sys
from contextlib import AsyncExitStack, asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVERS = {
    "mailagent.gmail_server": {"search_emails", "get_email", "prepare_email"},
    "mailagent.calendar_server": {"list_events", "check_availability", "prepare_event"},
}


class ToolRegistry:
    def __init__(self):
        self.tools = {}
        self.sessions = {}

    async def discover(self, session, allowed):
        cursor = None
        for _ in range(10):
            page = await asyncio.wait_for(session.list_tools(cursor=cursor), 15)
            for tool in page.tools:
                if tool.name not in allowed:
                    continue
                if tool.name in self.tools:
                    raise RuntimeError("Duplicate MCP tool name")
                self.tools[tool.name] = tool
                self.sessions[tool.name] = session
            cursor = page.nextCursor
            if not cursor:
                return
        raise RuntimeError("Too many MCP discovery pages")

    async def call(self, name, arguments):
        if name not in self.sessions or not isinstance(arguments, dict):
            raise ValueError("Unknown tool or invalid arguments")
        result = await asyncio.wait_for(
            self.sessions[name].call_tool(name, arguments), 30
        )
        if result.isError:
            return {"ok": False, "error": "MCP tool reported an error"}
        data = result.model_dump(mode="json", exclude_none=True)
        # Never pass binary content or arbitrary MCP metadata to the model.
        return {"ok": True, "data": data.get("structuredContent") or [
            item.get("text", "") for item in data.get("content", [])
            if item.get("type") == "text"
        ]}


@asynccontextmanager
async def connect_tools():
    async with AsyncExitStack() as stack:
        registry = ToolRegistry()
        for module, allowed in SERVERS.items():
            params = StdioServerParameters(command=sys.executable, args=["-m", module])
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await asyncio.wait_for(session.initialize(), 15)
            await registry.discover(session, allowed)
        yield registry
