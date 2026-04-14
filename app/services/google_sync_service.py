from googleapiclient.errors import HttpError
from mysql.connector import Error

from app.database.db import connect_db
from app.repositories.event_repository import (
    delete_event_by_external_id,
    delete_google_events,
    upsert_event_by_external_id,
)
from app.repositories.oauth_token_repository import delete_oauth_token
from app.repositories.sync_token_repository import (
    delete_google_sync_token,
    get_google_sync_token,
    save_google_sync_token,
)
from app.services.event_mapper import normalize_google_event
from app.services.google_events import (
    get_google_event_changes,
    get_google_events_for_one_year,
)

GOOGLE_PROVIDER = "google"


def sync_google_events() -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        sync_token = get_google_sync_token(cursor)

        if sync_token:
            sync_result = get_google_event_changes(sync_token)
            sync_type = "incremental"
        else:
            sync_result = get_google_events_for_one_year()
            sync_type = "initial"

        result = _apply_google_sync_result(cursor, sync_result, sync_type)
        connection.commit()

        return result
    except HttpError as error:
        if _is_google_sync_token_expired(error):
            _rollback_connection(connection)
            return reset_and_resync_google_events()

        _rollback_connection(connection)
        return {"error": str(error)}
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def reset_and_resync_google_events() -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        delete_google_events(cursor)
        delete_google_sync_token(cursor)
        connection.commit()

        result = sync_google_events()
        if "error" in result:
            return result

        result["reset_reason"] = "Google sync token expired"
        return result
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def reset_google_sync_state(clear_oauth_token: bool = False) -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        delete_google_events(cursor)
        delete_google_sync_token(cursor)

        if clear_oauth_token:
            delete_oauth_token(cursor, GOOGLE_PROVIDER)

        connection.commit()
        return {
            "provider": GOOGLE_PROVIDER,
            "events_deleted": True,
            "sync_token_deleted": True,
            "oauth_token_deleted": clear_oauth_token,
        }
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def _apply_google_sync_result(cursor, sync_result: dict, sync_type: str) -> dict:
    synced_count = 0
    deleted_count = 0

    for google_event in sync_result["events"]:
        if google_event.get("status") == "cancelled":
            delete_event_by_external_id(
                cursor=cursor,
                external_id_field=GOOGLE_PROVIDER + "_event_id",
                external_id=google_event.get("id"),
            )
            deleted_count += 1
            continue

        event_data = normalize_google_event(google_event)
        if not event_data:
            continue

        upsert_event_by_external_id(
            cursor=cursor,
            external_id_field=GOOGLE_PROVIDER + "_event_id",
            external_id=event_data["google_event_id"],
            event_data=event_data,
        )
        synced_count += 1

    if sync_result.get("next_sync_token"):
        save_google_sync_token(cursor, sync_result["next_sync_token"])

    return {
        "provider": GOOGLE_PROVIDER,
        "sync_type": sync_type,
        "synced_count": synced_count,
        "deleted_count": deleted_count,
        "has_sync_token": bool(sync_result.get("next_sync_token")),
    }


def _is_google_sync_token_expired(error: HttpError) -> bool:
    return getattr(error.resp, "status", None) == 410


def _rollback_connection(connection) -> None:
    if connection:
        connection.rollback()


def _close_db_resources(connection, cursor) -> None:
    if cursor:
        cursor.close()
    if connection and connection.is_connected():
        connection.close()
