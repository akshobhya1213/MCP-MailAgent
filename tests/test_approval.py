from unittest.mock import MagicMock
import pytest
from mailagent.approval import propose, execute_approved

def test_single_use():
    p = propose("email", to="demo@example.com", subject="Demo", body="Hello")
    state = {"pending_action": p}
    assert "Simulation" in execute_approved(state, p.nonce)
    with pytest.raises(ValueError):
        execute_approved(state, p.nonce)

def test_wrong_nonce():
    p = propose("email", to="demo@example.com", subject="Demo", body="Hello")
    with pytest.raises(ValueError):
        execute_approved({"pending_action": p}, "wrong")

def test_header_injection():
    with pytest.raises(ValueError):
        propose("email", to="demo@example.com", subject="Demo\nBcc: x@y.com", body="Hello")

def test_conflict_blocks_insert():
    p = propose("event", summary="Demo", start="2099-01-01T10:00:00+00:00", end="2099-01-01T11:00:00+00:00")
    api = MagicMock()
    api.freebusy.return_value.query.return_value.execute.return_value = {"calendars":{"primary":{"busy":[{}]}}}
    with pytest.raises(RuntimeError):
        execute_approved({"pending_action":p}, p.nonce, calendar=api, demo=False)
    api.events.assert_not_called()

def test_simulation_never_calls_api():
    p = propose("email", to="demo@example.com", subject="Demo", body="Hello")
    api = MagicMock()
    execute_approved({"pending_action":p}, p.nonce, gmail=api)
    api.users.assert_not_called()
