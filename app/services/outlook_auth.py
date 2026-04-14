import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests

from app.config.settings import settings
from app.database.db import connect_db
from app.repositories.oauth_token_repository import get_oauth_token, save_oauth_token
from app.services.oauth_flow import open_authorization_url, wait_for_callback_response


OUTLOOK_PROVIDER = "outlook"
TOKEN_EXPIRY_BUFFER_MINUTES = 1
SCOPES = [
    "https://graph.microsoft.com/Calendars.Read",
    "offline_access",
    "openid",
    "profile",
]


def get_outlook_access_token() -> str:
    _validate_outlook_oauth_settings()
    token_row = _get_saved_oauth_token(OUTLOOK_PROVIDER)

    if token_row and not _is_token_expired(token_row.get("expires_at")):
        return token_row["access_token"]

    if token_row and token_row.get("refresh_token"):
        token_data = _refresh_outlook_token(token_row["refresh_token"])
        _save_oauth_token(OUTLOOK_PROVIDER, token_data)
        return token_data["access_token"]

    token_data = _authorize_outlook_user()
    _save_oauth_token(OUTLOOK_PROVIDER, token_data)
    return token_data["access_token"]


def _validate_outlook_oauth_settings() -> None:
    if not settings.OUTLOOK_CLIENT_ID:
        raise ValueError("OUTLOOK_CLIENT_ID belum diisi di file .env")
    if not settings.OUTLOOK_CLIENT_SECRET:
        raise ValueError("OUTLOOK_CLIENT_SECRET belum diisi di file .env")
    if not settings.OUTLOOK_REDIRECT_URI:
        raise ValueError("OUTLOOK_REDIRECT_URI belum diisi di file .env")


def _authorize_outlook_user() -> dict:
    state = secrets.token_urlsafe(24)
    auth_url = (
        f"{_outlook_authority_base()}/oauth2/v2.0/authorize?"
        + urlencode(
            {
                "client_id": settings.OUTLOOK_CLIENT_ID,
                "response_type": "code",
                "redirect_uri": settings.OUTLOOK_REDIRECT_URI,
                "response_mode": "query",
                "scope": " ".join(SCOPES),
                "state": state,
            }
        )
    )

    open_authorization_url(auth_url)
    callback_params = wait_for_callback_response(settings.OUTLOOK_REDIRECT_URI, auth_url)

    if callback_params.get("error"):
        raise RuntimeError(
            callback_params.get("error_description") or callback_params["error"]
        )
    if callback_params.get("state") != state:
        raise RuntimeError("Outlook callback state tidak valid.")

    code = callback_params.get("code")
    if not code:
        raise RuntimeError("Outlook callback tidak mengandung authorization code.")

    return _request_outlook_token(
        {
            "client_id": settings.OUTLOOK_CLIENT_ID,
            "client_secret": settings.OUTLOOK_CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.OUTLOOK_REDIRECT_URI,
            "scope": " ".join(SCOPES),
        }
    )


def _refresh_outlook_token(refresh_token: str) -> dict:
    return _request_outlook_token(
        {
            "client_id": settings.OUTLOOK_CLIENT_ID,
            "client_secret": settings.OUTLOOK_CLIENT_SECRET,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "redirect_uri": settings.OUTLOOK_REDIRECT_URI,
            "scope": " ".join(SCOPES),
        }
    )


def _request_outlook_token(payload: dict) -> dict:
    response = requests.post(
        f"{_outlook_authority_base()}/oauth2/v2.0/token",
        data=payload,
        timeout=30,
    )
    response.raise_for_status()
    return _normalize_token_data(response.json())


def _normalize_token_data(token_data: dict) -> dict:
    return {
        "access_token": token_data.get("access_token"),
        "refresh_token": token_data.get("refresh_token"),
        "token_type": token_data.get("token_type"),
        "scope": token_data.get("scope", " ".join(SCOPES)),
        "expires_at": _format_expiry(_calculate_expiry(token_data.get("expires_in"))),
    }


def _outlook_authority_base() -> str:
    tenant_id = settings.OUTLOOK_TENANT_ID or "common"
    return f"https://login.microsoftonline.com/{tenant_id}"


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
