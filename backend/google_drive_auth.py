import json
import os

from google.auth.exceptions import RefreshError
from google.auth.transport.requests import Request
from google.oauth2 import service_account
from google.oauth2.credentials import Credentials as UserCredentials
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OAUTH_CLIENT_JSON = os.path.join(BASE_DIR, "oauth-client.json")
OAUTH_TOKEN_JSON = os.path.join(BASE_DIR, "google-oauth-token.json")
OAUTH_REDIRECT_PORT = int(os.environ.get("GOOGLE_OAUTH_PORT", "8080"))


def _resolve_path(path: str) -> str:
    if os.path.isabs(path):
        return path
    return os.path.join(BASE_DIR, path)


def _auto_relogin_enabled() -> bool:
    flag = os.environ.get("GOOGLE_AUTO_OAUTH_RELOGIN", "true").strip().lower()
    return flag not in ("0", "false", "no")


def _save_oauth_token(creds: UserCredentials) -> None:
    with open(OAUTH_TOKEN_JSON, "w", encoding="utf-8") as f:
        f.write(creds.to_json())


def _load_oauth_token() -> UserCredentials | None:
    if not os.path.isfile(OAUTH_TOKEN_JSON):
        return None
    return UserCredentials.from_authorized_user_file(OAUTH_TOKEN_JSON, SCOPES)


def _credentials_from_env() -> UserCredentials | None:
    refresh_token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN", "").strip()
    client_id = os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.environ.get("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    if not all((refresh_token, client_id, client_secret)):
        return None
    if refresh_token in ("...", "your_refresh_token"):
        return None
    return UserCredentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES,
    )


def run_oauth_browser_flow(*, open_browser: bool = True) -> UserCredentials:
    """Open browser once; returns credentials with a new refresh token."""
    if not os.path.isfile(OAUTH_CLIENT_JSON):
        raise ValueError(
            "oauth-client.json not found in backend/. "
            "Download OAuth client JSON from Google Cloud Console."
        )

    with open(OAUTH_CLIENT_JSON, encoding="utf-8") as f:
        client_config = json.load(f)

    redirect_uri = f"http://localhost:{OAUTH_REDIRECT_PORT}/"
    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    flow.redirect_uri = redirect_uri

    if open_browser:
        print(
            f"\n[Google OAuth] Opening browser for sign-in ({redirect_uri}) ...\n",
            flush=True,
        )

    return flow.run_local_server(
        port=OAUTH_REDIRECT_PORT,
        open_browser=open_browser,
        prompt="consent",
        access_type="offline",
    )


def _service_account_credentials():
    path = os.environ.get("GOOGLE_CREDENTIALS_JSON", "").strip()
    if not path:
        raise ValueError("GOOGLE_CREDENTIALS_JSON is not set.")
    path = _resolve_path(path)
    if not os.path.isfile(path):
        raise ValueError(f"Google credentials file not found: {path}")
    return service_account.Credentials.from_service_account_file(path, scopes=SCOPES)


def _oauth_credentials() -> UserCredentials:
    """
    Load OAuth credentials from google-oauth-token.json.
    Access tokens refresh automatically; if the refresh token is revoked,
    opens the browser once and saves the new token (no manual .env edit).
    """
    creds = _load_oauth_token()
    if creds is None:
        creds = _credentials_from_env()
        if creds is not None:
            _save_oauth_token(creds)

    if creds is None:
        if _auto_relogin_enabled() and os.path.isfile(OAUTH_CLIENT_JSON):
            creds = run_oauth_browser_flow()
            _save_oauth_token(creds)
            return creds
        raise ValueError(
            "Google OAuth not configured. Run once: python setup_google_oauth.py"
        )

    if creds.valid:
        return creds

    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save_oauth_token(creds)
            return creds
        except RefreshError:
            if not _auto_relogin_enabled():
                raise ValueError(
                    "Google OAuth refresh token expired. "
                    "Set GOOGLE_AUTO_OAUTH_RELOGIN=true or run: python setup_google_oauth.py"
                ) from None
            print(
                "\n[Google OAuth] Refresh token expired — opening browser to re-authorize...\n",
                flush=True,
            )
            creds = run_oauth_browser_flow()
            _save_oauth_token(creds)
            return creds

    if _auto_relogin_enabled() and os.path.isfile(OAUTH_CLIENT_JSON):
        creds = run_oauth_browser_flow()
        _save_oauth_token(creds)
        return creds

    raise ValueError(
        "Google OAuth credentials are invalid. Run: python setup_google_oauth.py"
    )


def _uses_oauth_fallback() -> bool:
    if os.environ.get("GOOGLE_CREDENTIALS_JSON", "").strip() and not os.path.isfile(
        OAUTH_TOKEN_JSON
    ):
        env_token = os.environ.get("GOOGLE_OAUTH_REFRESH_TOKEN", "").strip()
        if not env_token or env_token in ("...", "your_refresh_token"):
            return False
    if os.path.isfile(OAUTH_TOKEN_JSON):
        return True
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
