# MCP-MailAgent

An AI-powered email and calendar assistant built around the Model Context Protocol (MCP). The project aims to connect a conversational interface to Gmail and Google Calendar through dedicated MCP servers, with explicit approval for actions that change external data.

## Development status

Gmail MCP server and local OAuth flow implemented. Search and message metadata tools are read-only; draft previews do not send email. Calendar MCP server now supports event listing, free/busy checks and event previews. Gemini orchestration and MCP client discovery are implemented. A Streamlit interface supports bounded session history and an offline synthetic demo.

## Planned architecture

Streamlit interface → AI orchestration / MCP clients → Gmail and Calendar MCP servers → Google APIs.

## Local setup

Requires Python 3.11 or newer.

```sh
python -m venv .venv
# Activate the virtual environment for your operating system.
python -m pip install -e ".[dev]"
```

Never commit OAuth credentials, access tokens or API keys. Use local environment variables and ignored credential files.

## Gmail setup

Enable the Gmail API in Google Cloud and create a Desktop OAuth client. Save the client JSON locally as `credentials.json` (ignored by Git). Then run:

```sh
python -m mailagent.google_auth
python -m mailagent.gmail_server
```

The server uses MCP over stdio. Run mocked tests with `python -m pytest`. Live Gmail access requires your own OAuth consent.

## Calendar setup

Enable the Google Calendar API in the same Google Cloud project. With the Desktop OAuth client JSON saved locally as `credentials.json`, run:

```sh
python -m mailagent.calendar_auth
python -m mailagent.calendar_server
```

Calendar uses a separate, ignored `calendar_token.json` and read-only OAuth permissions. Tools accept ISO 8601 timestamps with timezone offsets (for example, `2026-12-05T10:00:00+05:30`). Availability applies to the primary calendar only. Event previews do not create events; write operations are not implemented yet. Both servers use MCP over stdio.

## Gemini agent

Set `GEMINI_API_KEY` in your local environment (or ignored `.env` file). Optionally set `GEMINI_MODEL`. Authorize Gmail and Calendar before requesting live data. Run `python -m mailagent.agent` for a single-turn CLI demo. The agent discovers six allowlisted tools over MCP stdio and limits tool rounds, calls and response size. External content is untrusted; prompt instructions are a mitigation, not a guarantee against injection. Only read and preview tools are exposed. Relevant email/calendar data is sent to Gemini when tools are used; use a test account or synthetic data for demonstrations. Live integration and tests must be verified locally.

## Chat interface

Run `streamlit run app.py` for an offline demo without credentials. For private local live use only, authorize Google, configure Gemini and set `MAILAGENT_ENABLE_LOCAL_LIVE=1` before launching `streamlit run app.py --server.address 127.0.0.1`. Never enable live mode on a public or shared deployment: it uses the local account's OAuth credentials. The UI keeps up to 12 messages in session state and passes bounded prior context to Gemini only in live mode with consent. Clear conversation resets the session history. The offline demo is deterministic and does not use MCP or Gemini. No external writes are enabled.
