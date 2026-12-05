"""Calendar MCP tools: read events, check availability, preview changes."""
from datetime import datetime, timedelta, timezone
from googleapiclient.discovery import build
from mcp.server.fastmcp import FastMCP
from mailagent.calendar_auth import load_calendar_credentials

mcp = FastMCP("mailagent-calendar")


def service():
    return build("calendar", "v3", credentials=load_calendar_credentials(), cache_discovery=False)


def interval(start: str, end: str):
    a, b = (datetime.fromisoformat(value.replace("Z", "+00:00")) for value in (start, end))
    if a.utcoffset() is None or b.utcoffset() is None:
        raise ValueError("Use ISO 8601 timestamps with timezone offsets")
    a, b = a.astimezone(timezone.utc), b.astimezone(timezone.utc)
    if b <= a or b - a > timedelta(days=31):
        raise ValueError("Interval must be positive and at most 31 days")
    return a.isoformat(), b.isoformat()


@mcp.tool()
def list_events(start: str, end: str, limit: int = 20) -> dict:
    """List primary-calendar events in an offset-aware ISO 8601 interval."""
    start, end = interval(start, end)
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    result = service().events().list(
        calendarId="primary", timeMin=start, timeMax=end,
        singleEvents=True, orderBy="startTime", maxResults=limit,
    ).execute()
    return {"events": [
        {"id": e.get("id"), "summary": e.get("summary", ""),
         "start": e.get("start"), "end": e.get("end"), "status": e.get("status")}
        for e in result.get("items", [])
    ], "truncated": bool(result.get("nextPageToken"))}


@mcp.tool()
def check_availability(start: str, end: str) -> dict:
    """Check whether the primary calendar has busy periods within the interval."""
    start, end = interval(start, end)
    result = service().freebusy().query(body={
        "timeMin": start, "timeMax": end, "items": [{"id": "primary"}],
    }).execute()
    calendars = result.get("calendars", {})
    # Google may return the resolved primary calendar ID instead of its alias.
    entry = calendars.get("primary")
    if entry is None and len(calendars) == 1:
        entry = next(iter(calendars.values()))
    if not entry or entry.get("errors") or not isinstance(entry.get("busy"), list):
        raise RuntimeError("Calendar availability could not be verified")
    return {"available": not entry["busy"], "busy": entry["busy"],
            "start": start, "end": end}


@mcp.tool()
def prepare_event(summary: str, start: str, end: str, description: str = "") -> dict:
    """Preview an event with a current availability check; never create it."""
    if not summary.strip() or len(summary) > 250:
        raise ValueError("Event title must contain 1–250 characters")
    start, end = interval(start, end)
    availability = check_availability(start, end)
    return {"action": "create_event", "status": "preview_only",
            "requires_approval": True, "summary": summary.strip(),
            "start": start, "end": end, "description": description,
            "availability": availability}


if __name__ == "__main__":
    mcp.run(transport="stdio")
