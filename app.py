"""Streamlit interface. Run locally for live mode; public demo is offline."""
import asyncio
import os
import streamlit as st
from mailagent.chat import contextual_prompt, demo_reply, MAX_HISTORY

st.set_page_config(page_title="MCP-MailAgent", page_icon="📬", layout="centered")
st.title("MCP-MailAgent")
st.caption("Email and calendar assistant · Model Context Protocol")

# Live access is deliberately opt-in at process startup, never on a public demo.
live_enabled = os.getenv("MAILAGENT_ENABLE_LOCAL_LIVE") == "1"
with st.sidebar:
    st.header("Workspace")
    mode = st.radio("Mode", ["Offline demo", "Local live"] if live_enabled else ["Offline demo"])
    if st.session_state.get("mode") != mode:
        st.session_state.messages = []
        st.session_state.mode = mode
    if st.button("Clear conversation"):
        st.session_state.messages = []
    st.caption("History is stored in this browser session only.")
    st.caption("Email and calendar writes are disabled.")

if mode == "Offline demo":
    st.info("Offline demo uses fictional examples. No Google or Gemini requests are made.")
else:
    st.warning("Local use only. Relevant conversation and tool data may be sent to Gemini. Do not expose this mode on a shared server.")
    consent = st.checkbox("I understand and consent to sending relevant data to Gemini.")
    if not consent:
        st.stop()

messages = st.session_state.setdefault("messages", [])
for message in messages:
    with st.chat_message(message["role"]):
        # Plain text avoids rendering remote images or links from untrusted content.
        st.text(message["content"])

question = st.chat_input("Ask about your inbox or calendar", max_chars=4000)
if question:
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        with st.spinner("Preparing response..."):
            try:
                if mode == "Offline demo":
                    answer = demo_reply(question)
                else:
                    from mailagent.agent import ask
                    answer = asyncio.run(ask(contextual_prompt(messages, question)))
            except Exception:
                answer = "Request failed. Check local API configuration and authorization, then retry."
            answer = str(answer)[:12000]
        st.text(answer)
    messages.extend([{"role": "user", "content": question},
                     {"role": "assistant", "content": answer}])
    del messages[:-MAX_HISTORY]
