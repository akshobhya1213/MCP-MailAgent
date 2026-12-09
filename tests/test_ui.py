"""Offline UI smoke tests; never access live services."""
from streamlit.testing.v1 import AppTest


def test_offline_chat(monkeypatch):
    monkeypatch.setenv("MAILAGENT_ENABLE_LOCAL_LIVE", "0")
    app = AppTest.from_file("app.py").run()
    assert not app.exception
    assert app.radio[0].options == ["Offline demo"]
    app.chat_input[0].set_value("Check my unread emails").run()
    assert not app.exception
    assert len(app.chat_message) == 2
    assert "fictional" in app.chat_message[1].text[0].value
