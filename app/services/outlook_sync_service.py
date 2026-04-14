from requests import HTTPError
from mysql.connector import Error

from app.database.db import connect_db
from app.repositories.event_repository import (
    delete_event_by_external_id,
    delete_outlook_events,
    upsert_event_by_external_id,
)
from app.repositories.oauth_token_repository import delete_oauth_token
from app.repositories.sync_token_repository import (
    delete_outlook_delta_link,
    get_outlook_delta_link,
    save_outlook_delta_link,
)
from app.services.event_mapper import normalize_outlook_event
from app.services.outlook_events import (
    get_outlook_event_changes,
    get_outlook_events_for_one_year,
)

OUTLOOK_PROVIDER = "outlook"


def sync_outlook_events() -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        delta_link = get_outlook_delta_link(cursor)

        if delta_link:
            sync_result = get_outlook_event_changes(delta_link)
            sync_type = "incremental"
        else:
            sync_result = get_outlook_events_for_one_year()
            sync_type = "initial"

        result = _apply_outlook_sync_result(cursor, sync_result, sync_type)

        connection.commit()
        return result
    except HTTPError as error:
        if _is_outlook_delta_link_expired(error):
            _rollback_connection(connection)
            return reset_and_resync_outlook_events()

        _rollback_connection(connection)
        return {"error": str(error)}
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def reset_and_resync_outlook_events() -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        delete_outlook_events(cursor)
        delete_outlook_delta_link(cursor)
        connection.commit()

        result = sync_outlook_events()
        if "error" in result:
            return result

        result["reset_reason"] = "Outlook delta link expired"
        return result
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def reset_outlook_sync_state(clear_oauth_token: bool = False) -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)
        delete_outlook_events(cursor)
        delete_outlook_delta_link(cursor)

        if clear_oauth_token:
            delete_oauth_token(cursor, OUTLOOK_PROVIDER)

        connection.commit()
        return {
            "provider": OUTLOOK_PROVIDER,
            "events_deleted": True,
            "delta_link_deleted": True,
            "oauth_token_deleted": clear_oauth_token,
        }
    except (Error, Exception) as error:
        _rollback_connection(connection)
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)


def _apply_outlook_sync_result(cursor, sync_result: dict, sync_type: str) -> dict:
    synced_count = 0
    deleted_count = 0

    for outlook_event in sync_result["events"]:
        if _is_removed_outlook_event(outlook_event):
            delete_event_by_external_id(
                cursor=cursor,
                external_id_field=OUTLOOK_PROVIDER + "_event_id",
                external_id=outlook_event.get("id"),
            )
            deleted_count += 1
            continue

        event_data = normalize_outlook_event(outlook_event)
        if not event_data:
            continue

        upsert_event_by_external_id(
            cursor=cursor,
            external_id_field=OUTLOOK_PROVIDER + "_event_id",
            external_id=event_data["outlook_event_id"],
            event_data=event_data,
        )
        synced_count += 1

    if sync_result.get("delta_link"):
        save_outlook_delta_link(cursor, sync_result["delta_link"])

    return {
        "provider": OUTLOOK_PROVIDER,
        "sync_type": sync_type,
        "synced_count": synced_count,
        "deleted_count": deleted_count,
        "has_delta_link": bool(sync_result.get("delta_link")),
    }


def _is_removed_outlook_event(outlook_event: dict) -> bool:
    return "@removed" in outlook_event


def _is_outlook_delta_link_expired(error: HTTPError) -> bool:
    response = getattr(error, "response", None)
    if not response or response.status_code not in {400, 410}:
        return False

    error_text = response.text.lower()
    return any(
        keyword in error_text
        for keyword in ("syncstatenotfound", "resyncrequired", "delta", "token")
    )


def _rollback_connection(connection) -> None:
    if connection:
        connection.rollback()


def _close_db_resources(connection, cursor) -> None:
    if cursor:
        cursor.close()
    if connection and connection.is_connected():
        connection.close()
