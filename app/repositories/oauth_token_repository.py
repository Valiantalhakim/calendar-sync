def get_oauth_token(cursor, provider: str) -> dict | None:
    cursor.execute(
        """
        SELECT
            provider,
            access_token,
            refresh_token,
            token_type,
            scope,
            expires_at
        FROM oauth_tokens
        WHERE provider = %s
        """,
        (provider,),
    )
    return cursor.fetchone()


def save_oauth_token(cursor, provider: str, token_data: dict) -> None:
    cursor.execute(
        """
        INSERT INTO oauth_tokens (
            provider,
            access_token,
            refresh_token,
            token_type,
            scope,
            expires_at
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            access_token = VALUES(access_token),
            refresh_token = COALESCE(VALUES(refresh_token), refresh_token),
            token_type = VALUES(token_type),
            scope = VALUES(scope),
            expires_at = VALUES(expires_at)
        """,
        (
            provider,
            token_data.get("access_token"),
            token_data.get("refresh_token"),
            token_data.get("token_type"),
            token_data.get("scope"),
            token_data.get("expires_at"),
        ),
    )


def delete_oauth_token(cursor, provider: str) -> None:
    cursor.execute(
        "DELETE FROM oauth_tokens WHERE provider = %s",
        (provider,),
    )
