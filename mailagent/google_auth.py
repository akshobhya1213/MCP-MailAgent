"""Local Google OAuth credentials for the read-only Gmail milestone."""
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

GMAIL_SCOPES = ("https://www.googleapis.com/auth/gmail.readonly",)


def load_gmail_credentials(
    token_path: str = "token.json",
    client_path: str = "credentials.json",
    interactive: bool = False,
) -> Credentials:
    """Load or refresh local credentials; consent is explicit and interactive."""
    path = Path(token_path)
    creds = (
        Credentials.from_authorized_user_file(str(path), list(GMAIL_SCOPES))
        if path.exists() else None
    )
    if creds and creds.valid and creds.has_scopes(GMAIL_SCOPES):
        return creds
    if creds and creds.expired and creds.refresh_token and creds.has_scopes(GMAIL_SCOPES):
        creds.refresh(Request())
    elif interactive:
        flow = InstalledAppFlow.from_client_secrets_file(client_path, list(GMAIL_SCOPES))
        creds = flow.run_local_server(port=0)
    else:
        raise RuntimeError("Authorize Gmail first: python -m mailagent.google_auth")
    if not creds or not creds.valid or not creds.has_scopes(GMAIL_SCOPES):
        raise RuntimeError("Required Gmail read permission was not granted.")
    path.write_text(creds.to_json(), encoding="utf-8")
    path.chmod(0o600)
    return creds


if __name__ == "__main__":
    load_gmail_credentials(interactive=True)
    print("Gmail authorization complete.")
