# MCP-MailAgent

An AI-powered email and calendar assistant built around the Model Context Protocol (MCP). The project aims to connect a conversational interface to Gmail and Google Calendar through dedicated MCP servers, with explicit approval for actions that change external data.

## Development status

Gmail MCP server and local OAuth flow implemented. Search and message metadata tools are read-only; draft previews do not send email. Calendar, AI orchestration and the interface are not yet implemented.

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
