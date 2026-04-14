from app.services.google_sync_service import reset_google_sync_state
from app.services.google_sync_service import sync_google_events
from app.services.outlook_sync_service import reset_outlook_sync_state
from app.services.outlook_sync_service import sync_outlook_events


def sync_all_calendar_events() -> dict:
    google_result = sync_google_events()
    outlook_result = sync_outlook_events()

    success = "error" not in google_result and "error" not in outlook_result

    return {
        "success": success,
        "google": google_result,
        "outlook": outlook_result,
    }


def reset_all_calendar_sync_state(clear_oauth_tokens: bool = False) -> dict:
    google_result = reset_google_sync_state(clear_oauth_token=clear_oauth_tokens)
    outlook_result = reset_outlook_sync_state(clear_oauth_token=clear_oauth_tokens)

    success = "error" not in google_result and "error" not in outlook_result

    return {
        "success": success,
        "google": google_result,
        "outlook": outlook_result,
    }
