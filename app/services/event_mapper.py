from datetime import datetime


def normalize_google_event(google_event: dict) -> dict | None:
    start_time = _extract_calendar_time(google_event.get("start", {}))
    end_time = _extract_calendar_time(google_event.get("end", {}))

    if not start_time or not end_time:
        return None

    return {
        "title": google_event.get("summary", "(No title)"),
        "description": google_event.get("description", ""),
        "start_time": _to_mysql_datetime(start_time),
        "end_time": _to_mysql_datetime(end_time),
        "google_event_id": google_event.get("id"),
        "outlook_event_id": None,
    }


def normalize_outlook_event(outlook_event: dict) -> dict | None:
    start_time = outlook_event.get("start", {}).get("dateTime")
    end_time = outlook_event.get("end", {}).get("dateTime")

    if not start_time or not end_time:
        return None

    return {
        "title": outlook_event.get("subject", "(No title)"),
        "description": outlook_event.get("bodyPreview", ""),
        "start_time": _to_mysql_datetime(start_time),
        "end_time": _to_mysql_datetime(end_time),
        "google_event_id": None,
        "outlook_event_id": outlook_event.get("id"),
    }


def _extract_calendar_time(time_data: dict) -> str | None:
    return time_data.get("dateTime") or time_data.get("date")


def _to_mysql_datetime(value: str) -> str:
    if "T" not in value:
        return f"{value} 00:00:00"

    clean_value = value.replace("Z", "+00:00")
    parsed_datetime = datetime.fromisoformat(clean_value)

    return parsed_datetime.replace(tzinfo=None).strftime("%Y-%m-%d %H:%M:%S")
