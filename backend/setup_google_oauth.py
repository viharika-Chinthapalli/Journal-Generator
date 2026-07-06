"""
One-time setup: authorize your personal Google account for My Drive uploads.

Google Cloud Console (same project):
  1. Enable Google Drive API + Google Sheets API
  2. OAuth consent screen → add your email as test user (if Testing mode)
  3. Credentials → OAuth client ID → Desktop app (recommended)
     OR Web application with redirect URI: http://localhost:8080/
  4. Download JSON → save as backend/oauth-client.json

Run:
  cd backend
  .\\venv\\Scripts\\Activate.ps1
  python setup_google_oauth.py
"""

import json
import os

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CLIENT_JSON = os.path.join(BASE_DIR, "oauth-client.json")
REDIRECT_PORT = 8080
REDIRECT_URI = f"http://localhost:{REDIRECT_PORT}/"


def main():
    if not os.path.isfile(CLIENT_JSON):
        print(f"Missing {CLIENT_JSON}")
        return

    with open(CLIENT_JSON, encoding="utf-8") as f:
        client_config = json.load(f)

    if "web" in client_config and "installed" not in client_config:
        print(
            "Note: Web OAuth client detected.\n"
            f"Ensure this redirect URI is in Google Cloud Console → Credentials → "
            f"your OAuth client → Authorized redirect URIs:\n  {REDIRECT_URI}\n"
        )

    flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
    flow.redirect_uri = REDIRECT_URI

    print(f"Opening browser for sign-in (redirect: {REDIRECT_URI}) ...")
    creds = flow.run_local_server(port=REDIRECT_PORT, open_browser=True)

    client_section = client_config.get("installed") or client_config.get("web", {})

    print("\n--- Add to backend/.env ---\n")
    print("GOOGLE_USE_OAUTH=true")
    print(f"GOOGLE_OAUTH_CLIENT_ID={client_section['client_id']}")
    print(f"GOOGLE_OAUTH_CLIENT_SECRET={client_section['client_secret']}")
    print(f"GOOGLE_OAUTH_REFRESH_TOKEN={creds.refresh_token}")
    print("\nRestart the backend after saving .env.\n")


if __name__ == "__main__":
    main()
