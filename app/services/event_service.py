from mysql.connector import Error

from app.database.db import connect_db
from app.repositories.event_repository import get_all_events


def get_events() -> dict:
    connection = None
    cursor = None

    try:
        connection = connect_db()
        cursor = connection.cursor(dictionary=True)

        return {"events": get_all_events(cursor)}
    except Error as error:
        return {"error": str(error)}
    finally:
        _close_db_resources(connection, cursor)

def _close_db_resources(connection, cursor) -> None:
    if cursor:
        cursor.close()
    if connection and connection.is_connected():
        connection.close()
