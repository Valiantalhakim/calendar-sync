EXTERNAL_ID_FIELDS = ("google_event_id", "outlook_event_id")

SELECT_EVENT_QUERY = """
SELECT
    id,
    title,
    description,
    start_time,
    end_time,
    google_event_id,
    outlook_event_id,
    created_at
FROM events
"""


def insert_event(cursor, data: dict) -> int:
    query = """
    INSERT INTO events (
        title,
        description,
        start_time,
        end_time,
        google_event_id,
        outlook_event_id
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    """
    values = (
        data.get("title"),
        data.get("description"),
        data.get("start_time"),
        data.get("end_time"),
        data.get("google_event_id"),
        data.get("outlook_event_id"),
    )

    cursor.execute(query, values)
    return cursor.lastrowid
def get_all_events(cursor) -> list:
    cursor.execute(f"{SELECT_EVENT_QUERY} ORDER BY start_time ASC")
    return cursor.fetchall()


def upsert_event_by_external_id(
    cursor,
    external_id_field: str,
    external_id: str,
    event_data: dict,
) -> None:
    _validate_external_id_field(external_id_field)

    cursor.execute(
        f"SELECT id FROM events WHERE {external_id_field} = %s",
        (external_id,),
    )
    existing_event = cursor.fetchone()

    if existing_event:
        query = f"""
        UPDATE events
        SET
            title = %s,
            description = %s,
            start_time = %s,
            end_time = %s,
            google_event_id = COALESCE(%s, google_event_id),
            outlook_event_id = COALESCE(%s, outlook_event_id)
        WHERE id = %s
        """
        values = (
            event_data.get("title"),
            event_data.get("description"),
            event_data.get("start_time"),
            event_data.get("end_time"),
            event_data.get("google_event_id"),
            event_data.get("outlook_event_id"),
            existing_event["id"],
        )
        cursor.execute(query, values)
        return

    insert_event(cursor, event_data)


def delete_event_by_external_id(
    cursor,
    external_id_field: str,
    external_id: str,
) -> None:
    _validate_external_id_field(external_id_field)

    if not external_id:
        return

    cursor.execute(
        f"DELETE FROM events WHERE {external_id_field} = %s",
        (external_id,),
    )


def delete_google_events(cursor) -> None:
    cursor.execute("DELETE FROM events WHERE google_event_id IS NOT NULL")


def delete_outlook_events(cursor) -> None:
    cursor.execute("DELETE FROM events WHERE outlook_event_id IS NOT NULL")


def _validate_external_id_field(external_id_field: str) -> None:
    if external_id_field not in EXTERNAL_ID_FIELDS:
        raise ValueError(f"Invalid external id field: {external_id_field}")
