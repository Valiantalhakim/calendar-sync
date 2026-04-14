from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from zoneinfo import ZoneInfoNotFoundError

import requests

from app.services.outlook_auth import get_outlook_access_token


DEFAULT_TIME_ZONE = "Asia/Makassar"
DEFAULT_UTC_OFFSET = timezone(timedelta(hours=8))
GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"
OUTLOOK_TIME_RANGE_DAYS = 365


def get_outlook_events_for_one_year() -> dict:
    access_token = get_outlook_access_token()
    start_time, end_time = _get_initial_sync_window()

    return _fetch_outlook_delta(
        access_token=access_token,
        url=f"{GRAPH_BASE_URL}/me/calendarView/delta",
        params={
            "startDateTime": start_time,
            "endDateTime": end_time,
            "$select": "id,subject,bodyPreview,start,end",
        },
    )


def get_outlook_event_changes(delta_link: str) -> dict:
    access_token = get_outlook_access_token()
    return _fetch_outlook_delta(
        access_token=access_token,
        url=delta_link,
        params=None,
    )


def _fetch_outlook_delta(access_token: str, url: str, params: dict | None) -> dict:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Prefer": f'outlook.timezone="{DEFAULT_TIME_ZONE}"',
    }

    events = []
    delta_link = None

    while url:
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()

        result = response.json()
        events.extend(result.get("value", []))
        url = result.get("@odata.nextLink")
        delta_link = result.get("@odata.deltaLink", delta_link)
        params = None

    return {
        "events": events,
        "delta_link": delta_link,
    }


def _get_initial_sync_window() -> tuple[str, str]:
    time_zone = _resolve_outlook_timezone()
    now = datetime.now(time_zone).replace(microsecond=0)
    window_start = now
    window_end = now + timedelta(days=OUTLOOK_TIME_RANGE_DAYS)
    return window_start.isoformat(), window_end.isoformat()


def _resolve_outlook_timezone():
    try:
        return ZoneInfo(DEFAULT_TIME_ZONE)
    except ZoneInfoNotFoundError:
        return DEFAULT_UTC_OFFSET
