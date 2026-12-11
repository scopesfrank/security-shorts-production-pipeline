#!/usr/bin/env python3
"""Sanitized excerpt of the YouTube upload runner (YouTube Data API v3, private-first).

This is a CONDENSED ILLUSTRATION of the mechanics, not the live tooling.
- Uses the official YouTube Data API v3 (google-api-python-client) with OAuth 2.0.
- Holds NO credentials: the OAuth client secret and the refresh token live OUTSIDE the repo.
  The token is read from a local file the operator authorizes once (first run: the consent flow).
- All safety settings are set EXPLICITLY, never left to API defaults.
- Operator paths / channel id / client credentials are placeholders here.
"""

from __future__ import annotations

import os
import sys

# youtube.upload = write; youtube.readonly = the read-back verification.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]

# Paths kept OUT of the repository (never committed): see SECURITY.md.
CLIENT_SECRET = "<operator>/client_secret.json"
TOKEN = "<operator>/token.json"


# --------------------------------------------------------------- auth (OAuth 2.0)
def service():
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    if os.path.exists(TOKEN):                     # first run: no token file yet
        creds = Credentials.from_authorized_user_file(TOKEN, SCOPES)
    if creds is None or not creds.valid:
        if creds is not None and creds.expired and creds.refresh_token:
            creds.refresh(Request())              # silent refresh
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_SECRET, SCOPES)
            creds = flow.run_local_server(port=0, prompt="consent")  # owner consent
        with open(TOKEN, "w", encoding="utf-8") as fh:
            fh.write(creds.to_json())
    return build("youtube", "v3", credentials=creds)


# --------------------------------------------------------------- insert body
def build_body(title: str, description: str, category_id: str = "28") -> dict:
    """Every safety flag is set explicitly - never rely on API defaults."""
    return {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "categoryId": category_id,
            "defaultLanguage": "de",
        },
        "status": {
            "privacyStatus": "private",         # explicit! default is public since 2026-11-02
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,      # EU-AI-Act / YouTube AI disclosure (A/S)
        },
        "paidProductPlacementDetails": {"hasPaidProductPlacement": False},
    }


# --------------------------------------------------------------- upload + verify
def run_upload(mp4_path: str, title: str, description: str) -> str:
    from googleapiclient.http import MediaFileUpload

    yt = service()
    media = MediaFileUpload(mp4_path, chunksize=-1, resumable=True)
    req = yt.videos().insert(
        part="snippet,status,paidProductPlacementDetails",
        body=build_body(title, description),
        media_body=media,
        notifySubscribers=False,
    )
    resp = None
    while resp is None:                 # resumable upload
        _status, resp = req.next_chunk()
    video_id = resp["id"]

    # VERIFY (not optional): a successful call is not a successful upload - read it back.
    row = yt.videos().list(part="status", id=video_id).execute()["items"][0]
    status = row["status"]
    # Explicit non-zero exits, not `assert` - `assert` is stripped under `python -O`.
    if status.get("privacyStatus") != "private":
        sys.exit("verify failed: visibility is not PRIVATE")
    if status.get("containsSyntheticMedia") is not True:
        sys.exit("verify failed: AI disclosure not confirmed")
    return video_id


# helpers (progress print, metadata DB read/write) omitted.
if __name__ == "__main__":
    vid = run_upload("<mp4>", "<title>", "<description>")
    print(f"[api_upload] ok, video id {vid} (private, AI-labelled)")
