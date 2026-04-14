import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
from google.oauth2.credentials import Credentials

from app.config.settings import settings
from app.database.db import connect_db
from app.repositories.oauth_token_repository import get_oauth_token, save_oauth_token
from app.services.oauth_flow import open_authorization_url, wait_for_callback_response


GOOGLE_PROVIDER = "google"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_EXPIRY_BUFFER_MINUTES = 1
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


def get_google_credentials() -> Credentials:
    _validate_google_oauth_settings()
    token_row = _get_saved_oauth_token(GOOGLE_PROVIDER)

    if token_row and not _is_token_expired(token_row.get("expires_at")):
        return _build_google_credentials(token_row)

    if token_row and token_row.get("refresh_token"):
        token_data = _refresh_google_token(token_row["refresh_token"])
        _save_oauth_token(GOOGLE_PROVIDER, token_data)
        return _build_google_credentials(token_data)

    token_data = _authorize_google_user()
    _save_oauth_token(GOOGLE_PROVIDER, token_data)
    return _build_google_credentials(token_data)


def _validate_google_oauth_settings() -> None:
    if not settings.GOOGLE_CLIENT_ID:
        raise ValueError("GOOGLE_CLIENT_ID belum diisi di file .env")
    if not settings.GOOGLE_CLIENT_SECRET:
        raise ValueError("GOOGLE_CLIENT_SECRET belum diisi di file .env")
    if not settings.GOOGLE_REDIRECT_URI:
        raise ValueError("GOOGLE_REDIRECT_URI belum diisi di file .env")


def _authorize_google_user() -> dict:
    state = secrets.token_urlsafe(24)
    auth_url = GOOGLE_AUTH_URL + "?" + urlencode(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "include_granted_scopes": "true",
            "state": state,
        }
    )

    open_authorization_url(auth_url)
    callback_params = wait_for_callback_response(settings.GOOGLE_REDIRECT_URI, auth_url)

    if callback_params.get("error"):
        raise RuntimeError(
            callback_params.get("error_description") or callback_params["error"]
        )
    if callback_params.get("state") != state:
        raise RuntimeError("Google callback state tidak valid.")

    code = callback_params.get("code")
    if not code:
        raise RuntimeError("Google callback tidak mengandung authorization code.")

    return _request_google_token(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        }
    )


def _refresh_google_token(refresh_token: str) -> dict:
    return _request_google_token(
        {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    )


def _request_google_token(payload: dict) -> dict:
    response = requests.post(
        GOOGLE_TOKEN_URL,
        data=payload,
        timeout=30,
    )
    response.raise_for_status()
    return _normalize_token_data(response.json())


def _normalize_token_data(token_data: dict) -> dict:
    return {
        "access_token": token_data.get("access_token"),
        "refresh_token": token_data.get("refresh_token"),
        "token_type": token_data.get("token_type", "Bearer"),
        "scope": token_data.get("scope", " ".join(SCOPES)),
        "expires_at": _format_expiry(_calculate_expiry(token_data.get("expires_in"))),
    }


def _build_google_credentials(token_data: dict) -> Credentials:
    return Credentials(
        token=token_data.get("access_token"),
        refresh_token=token_data.get("refresh_token"),
        token_uri=GOOGLE_TOKEN_URL,
        client_id=settings.GOOGLE_CLIENT_ID,
        client_secret=settings.GOOGLE_CLIENT_SECRET,
        scopes=_extract_scopes(token_data.get("scope")),
    )


def _extract_scopes(scope_value) -> list[str]:
    if not scope_value:
        return SCOPES
    if isinstance(scope_value, str):
        return scope_value.split()
    return list(scope_value)


def _get_saved_oauth_token(provider: str) -> dict | None:
    connection = connect_db()
    cursor = connection.cursor(dictionary=True)
    try:
        return get_oauth_token(cursor, provider)
    finally:
        cursor.close()
        connection.close()


def _save_oauth_token(provider: str, token_data: dict) -> None:
    connection = connect_db()
    cursor = connection.cursor(dictionary=True)
    try:
        save_oauth_token(cursor, provider, token_data)
        connection.commit()
    finally:
        cursor.close()
        connection.close()


def _is_token_expired(expires_at) -> bool:
    if not expires_at:
        return True

    if not isinstance(expires_at, datetime):
        expires_at = datetime.fromisoformat(str(expires_at))

    return expires_at <= datetime.utcnow() + timedelta(
        minutes=TOKEN_EXPIRY_BUFFER_MINUTES
    )


def _calculate_expiry(expires_in) -> datetime | None:
    if not expires_in:
        return None
    return datetime.utcnow() + timedelta(seconds=int(expires_in))


def _format_expiry(expires_at):
    if not expires_at:
        return None
    if isinstance(expires_at, datetime):
        return expires_at.replace(tzinfo=None)
    return expires_at
