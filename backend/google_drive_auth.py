import os

from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials as UserCredentials
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def _resolve_path(path: str) -> str:
    if os.path.isabs(path):
        return path
    base_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_dir, path)


def _service_account_credentials():
    path = os.environ.get("GOOGLE_CREDENTIALS_JSON", "").strip()
    if not path:
        raise ValueError("GOOGLE_CREDENTIALS_JSON is not set.")
    path = _resolve_path(path)
    if not os.path.isfile(path):
        raise ValueError(f"Google credentials file not found: {path}")
    return service_account.Credentials.from_service_account_file(path, scopes=SCOPES)


def _oauth_credentials() -> UserCredentials:
    refresh_token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN", "").strip()
    client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()

    if not all((refresh_token, client_id, client_secret)):
        raise ValueError("OAuth credentials are incomplete.")

    creds = UserCredentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )
    creds.refresh(Request())
    return creds


def _uses_oauth_fallback() -> bool:
    """OAuth is only used when no service account JSON is configured."""
    if os.environ.get("GOOGLE_CREDENTIALS_JSON", "").strip():
        return False
    token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN", "").strip()
    return bool(token) and token not in ("...", "your_refresh_token")


def _use_oauth() -> bool:
    flag = os.environ.get("GOOGLE_USE_OAUTH", "").strip().lower()
    if flag in ("1", "true", "yes"):
        return True
    return _uses_oauth_fallback()


def get_drive_credentials():
    """OAuth when GOOGLE_USE_OAUTH=true (My Drive folders). Service account for Shared Drive."""
    if _use_oauth():
        return _oauth_credentials(), "oauth"
    if os.environ.get("GOOGLE_CREDENTIALS_JSON", "").strip():
        creds = _service_account_credentials()
        return creds, "service_account"
    raise ValueError(
        "Google Drive not configured. For Shared Drive: set GOOGLE_CREDENTIALS_JSON. "
        "For My Drive (e.g. Aurora): set GOOGLE_USE_OAUTH=true and run setup_google_oauth.py"
    )


def get_drive_service():
    creds, auth_mode = get_drive_credentials()
    drive = build("drive", "v3", credentials=creds)
    account_label = "your Google account" if auth_mode == "oauth" else creds.service_account_email
    return drive, auth_mode, account_label


def get_sheets_service():
    creds, _ = get_drive_credentials()
    return build("sheets", "v4", credentials=creds)


def google_drive_configured() -> bool:
    try:
        get_drive_credentials()
        return bool(os.environ.get("GOOGLE_OUTPUT_FOLDER_ID", "").strip())
    except Exception:
        return False
