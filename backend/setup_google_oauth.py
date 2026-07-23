"""
One-time (or rare) Google OAuth setup for My Drive uploads.

After the first sign-in, tokens are saved to google-oauth-token.json and
access tokens refresh automatically. If the refresh token expires, the backend
opens the browser again and updates the token file — no manual .env edits.

Prerequisites (Google Cloud Console):
  1. Enable Google Drive API + Google Sheets API
  2. OAuth consent screen → add your email as test user (if Testing mode)
  3. Credentials → OAuth client ID → Desktop or Web app
     Web app redirect URI: http://localhost:8080/
  4. Download JSON → save as backend/oauth-client.json

Run:
  cd backend
  .\\venv\\Scripts\\Activate.ps1
  python setup_google_oauth.py
"""

import os

from google_drive_auth import OAUTH_TOKEN_JSON, _save_oauth_token, run_oauth_browser_flow


def main():
    creds = run_oauth_browser_flow(open_browser=True)
    _save_oauth_token(creds)

    print("\n--- Saved ---\n")
    print(f"Token file: {OAUTH_TOKEN_JSON}")
    print("GOOGLE_USE_OAUTH=true  (in .env)")
    print("\nAccess tokens refresh automatically. Re-run this script only if")
    print("auto browser re-login is disabled (GOOGLE_AUTO_OAUTH_RELOGIN=false).\n")


if __name__ == "__main__":
    main()
