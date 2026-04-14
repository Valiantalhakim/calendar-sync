from app.services.google_sync_service import reset_google_sync_state
from app.services.google_sync_service import sync_google_events
from app.services.event_service import get_events
from app.services.outlook_sync_service import (
    reset_outlook_sync_state,
    sync_outlook_events,
)
from app.services.sync_service import (
    reset_all_calendar_sync_state,
    sync_all_calendar_events,
)

def get_events_controller() -> dict:
    try:
        result = get_events()
        if "error" in result:
            return _build_error_response("Failed to get events", result)

        return {
            "success": True,
            "message": "Events fetched successfully",
            "data": result.get("events", []),
        }
    except Exception as error:
        return {
            "success": False,
            "message": str(error),
            "data": None,
        }

def sync_google_events_controller() -> dict:
    return _build_sync_response(
        sync_google_events(),
        success_message="Google Calendar synced successfully",
        failed_message="Failed to sync Google Calendar",
    )


def sync_outlook_events_controller() -> dict:
    return _build_sync_response(
        sync_outlook_events(),
        success_message="Outlook Calendar synced successfully",
        failed_message="Failed to sync Outlook Calendar",
    )


def sync_all_calendar_events_controller() -> dict:
    try:
        result = sync_all_calendar_events()

        if not result.get("success"):
            return _build_error_response("Calendar sync completed with errors", result)

        return {
            "success": True,
            "message": "All calendars synced successfully",
            "data": result,
        }
    except Exception as error:
        return {
            "success": False,
            "message": str(error),
            "data": None,
        }


def reset_google_sync_state_controller(clear_oauth_token: bool = False) -> dict:
    return _build_sync_response(
        reset_google_sync_state(clear_oauth_token=clear_oauth_token),
        success_message="Google Calendar sync state reset successfully",
        failed_message="Failed to reset Google Calendar sync state",
    )


def reset_outlook_sync_state_controller(clear_oauth_token: bool = False) -> dict:
    return _build_sync_response(
        reset_outlook_sync_state(clear_oauth_token=clear_oauth_token),
        success_message="Outlook Calendar sync state reset successfully",
        failed_message="Failed to reset Outlook Calendar sync state",
    )


def reset_all_calendar_sync_state_controller(clear_oauth_tokens: bool = False) -> dict:
    try:
        result = reset_all_calendar_sync_state(clear_oauth_tokens=clear_oauth_tokens)

        if not result.get("success"):
            return _build_error_response(
                "Calendar sync state reset completed with errors",
                result,
            )

        return {
            "success": True,
            "message": "All calendar sync states reset successfully",
            "data": result,
        }
    except Exception as error:
        return {
            "success": False,
            "message": str(error),
            "data": None,
        }


def _build_sync_response(
    result: dict,
    success_message: str,
    failed_message: str,
) -> dict:
    if "error" in result:
        return _build_error_response(failed_message, result)

    return {
        "success": True,
        "message": success_message,
        "data": result,
    }
def _build_error_response(message: str, data) -> dict:
    return {
        "success": False,
        "message": message,
        "data": data,
    }
