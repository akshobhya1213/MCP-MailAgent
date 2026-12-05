"""Separate, read-only OAuth credentials for Calendar."""
from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ("https://www.googleapis.com/auth/calendar.readonly",)


def load_calendar_credentials(interactive: bool = False) -> Credentials:
    path = Path("calendar_token.json")
    creds = Credentials.from_authorized_user_file(str(path)) if path.exists() else None
    if creds and creds.valid and creds.has_scopes(SCOPES):
        return creds
    if creds and creds.expired and creds.refresh_token and creds.has_scopes(SCOPES):
        creds.refresh(Request())
    elif interactive:
        creds = InstalledAppFlow.from_client_secrets_file(
            "credentials.json", list(SCOPES)
        ).run_local_server(port=0)
    else:
        raise RuntimeError("Authorize Calendar first: python -m mailagent.calendar_auth")
    if not creds or not creds.valid or not creds.has_scopes(SCOPES):
        raise RuntimeError("Calendar read permission is required")
    import os
    import tempfile
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix="calendar_token.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(creds.to_json())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    return creds


if __name__ == "__main__":
    load_calendar_credentials(interactive=True)
    print("Calendar authorization complete.")
