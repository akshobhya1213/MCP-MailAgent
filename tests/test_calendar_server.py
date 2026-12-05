from unittest.mock import MagicMock, patch
import pytest
from mailagent.calendar_server import interval, list_events, check_availability, prepare_event

START = "2026-12-05T10:00:00+05:30"
END = "2026-12-05T11:00:00+05:30"


def test_interval_normalizes_to_utc():
    assert interval(START, END)[0] == "2026-12-05T04:30:00+00:00"


@pytest.mark.parametrize("start,end", [(END, START), ("2026-12-05T10:00:00", END)])
def test_invalid_interval(start, end):
    with pytest.raises(ValueError):
        interval(start, end)


def test_list_events_reports_truncation():
    api = MagicMock()
    api.events.return_value.list.return_value.execute.return_value = {
        "items": [{"id": "sample", "summary": "Demo"}], "nextPageToken": "next"
    }
    with patch("mailagent.calendar_server.service", return_value=api):
        result = list_events(START, END)
    assert result["events"][0]["summary"] == "Demo"
    assert result["truncated"] is True


def test_availability_fails_closed():
    api = MagicMock()
    api.freebusy.return_value.query.return_value.execute.return_value = {
        "calendars": {"primary": {"errors": [{"reason": "notFound"}]}}
    }
    with patch("mailagent.calendar_server.service", return_value=api):
        with pytest.raises(RuntimeError):
            check_availability(START, END)


def test_preview_does_not_write():
    api = MagicMock()
    api.freebusy.return_value.query.return_value.execute.return_value = {
        "calendars": {"primary": {"busy": []}}
    }
    with patch("mailagent.calendar_server.service", return_value=api):
        result = prepare_event("Demo", START, END)
    assert result["status"] == "preview_only"
    assert result["requires_approval"] is True
    assert result["availability"]["available"] is True
    api.events.assert_not_called()
