from unittest.mock import MagicMock, patch

import pytest

from mailagent.gmail_server import search_emails, prepare_email


def test_search_returns_metadata():
    api = MagicMock()
    messages = api.users.return_value.messages.return_value
    messages.list.return_value.execute.return_value = {"messages": [{"id": "123"}]}
    messages.get.return_value.execute.return_value = {
        "id": "123", "snippet": "Example", "labelIds": ["UNREAD"],
        "payload": {"headers": [{"name": "Subject", "value": "Interview"}]},
    }
    with patch("mailagent.gmail_server.service", return_value=api):
        result = search_emails("is:unread", 1)
    assert result[0]["subject"] == "Interview"
    assert result[0]["unread"] is True
    messages.list.assert_called_once_with(userId="me", q="is:unread", maxResults=1)


def test_search_rejects_invalid_limit():
    with pytest.raises(ValueError):
        search_emails(limit=26)


def test_draft_is_preview_only():
    result = prepare_email("example@example.com", "Hello", "Test")
    assert result["requires_approval"] is True
    assert result["status"] == "preview_only"


def test_reject_header_injection():
    with pytest.raises(ValueError):
        prepare_email("example@example.com", "Hello\nBcc: other@example.com", "Test")
