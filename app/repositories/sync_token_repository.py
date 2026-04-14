GOOGLE_PROVIDER = "google"
OUTLOOK_PROVIDER = "outlook"


def get_google_sync_token(cursor) -> str | None:
    cursor.execute(
        """
        SELECT sync_token
        FROM calendar_sync_tokens
        WHERE provider = %s
        """,
        (GOOGLE_PROVIDER,),
    )
    row = cursor.fetchone()

    if not row:
        return None

    return row.get("sync_token")


def save_google_sync_token(cursor, sync_token: str) -> None:
    cursor.execute(
        """
        INSERT INTO calendar_sync_tokens (provider, sync_token)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE sync_token = VALUES(sync_token)
        """,
        (GOOGLE_PROVIDER, sync_token),
    )


def delete_google_sync_token(cursor) -> None:
    cursor.execute(
        "DELETE FROM calendar_sync_tokens WHERE provider = %s",
        (GOOGLE_PROVIDER,),
    )


def get_outlook_delta_link(cursor) -> str | None:
    cursor.execute(
        """
        SELECT delta_link
        FROM calendar_sync_tokens
        WHERE provider = %s
        """,
        (OUTLOOK_PROVIDER,),
    )
    row = cursor.fetchone()

    if not row:
        return None

    return row.get("delta_link")


def save_outlook_delta_link(cursor, delta_link: str) -> None:
    cursor.execute(
        """
        INSERT INTO calendar_sync_tokens (provider, delta_link)
        VALUES (%s, %s)
        ON DUPLICATE KEY UPDATE delta_link = VALUES(delta_link)
        """,
        (OUTLOOK_PROVIDER, delta_link),
    )


def delete_outlook_delta_link(cursor) -> None:
    cursor.execute(
        "DELETE FROM calendar_sync_tokens WHERE provider = %s",
        (OUTLOOK_PROVIDER,),
    )
