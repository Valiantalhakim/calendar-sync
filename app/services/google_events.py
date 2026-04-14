from datetime import datetime, timedelta, timezone

from googleapiclient.discovery import build

from app.services.google_auth import get_google_credentials


DEFAULT_TIME_ZONE = "Asia/Makassar"
DEFAULT_UTC_OFFSET = timezone(timedelta(hours=8))
INITIAL_SYNC_WINDOW_DAYS = 365


def get_calendar_service():
    credentials = get_google_credentials()
    return build("calendar", "v3", credentials=credentials)


def get_google_events_for_one_year() -> dict:
    service = get_calendar_service()
    time_min, time_max = _get_initial_sync_window()

    events = []
    page_token = None
    next_sync_token = None

    while True:
        result = service.events().list(
            calendarId="primary",
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            pageToken=page_token,
        ).execute()

        events.extend(result.get("items", []))
        page_token = result.get("nextPageToken")
        next_sync_token = result.get("nextSyncToken", next_sync_token)

        if not page_token:
            break

    return {
        "events": events,
        "next_sync_token": next_sync_token,
    }


def _get_initial_sync_window() -> tuple[str, str]:
    now = datetime.now(DEFAULT_UTC_OFFSET).replace(microsecond=0)
    window_start = now
    window_end = now + timedelta(days=INITIAL_SYNC_WINDOW_DAYS)
    return window_start.isoformat(), window_end.isoformat()


def get_google_event_changes(sync_token: str) -> dict:
    service = get_calendar_service()
    events = []
    page_token = None
    next_sync_token = None

    while True:
        result = service.events().list(
            calendarId="primary",
            syncToken=sync_token,
            pageToken=page_token,
        ).execute()

        events.extend(result.get("items", []))
        page_token = result.get("nextPageToken")
        next_sync_token = result.get("nextSyncToken", next_sync_token)

        if not page_token:
            break

    return {
        "events": events,
        "next_sync_token": next_sync_token,
    }
