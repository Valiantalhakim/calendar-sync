import mysql.connector
from mysql.connector import MySQLConnection

from app.config.settings import settings


def connect_db() -> MySQLConnection:
    return mysql.connector.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        database=settings.DB_NAME,
    )


def get_connection() -> MySQLConnection:
    return connect_db()


if __name__ == "__main__":
    db = connect_db()
    cursor = None
    try:
        if db.is_connected():
            cursor = db.cursor()
            cursor.execute("SELECT DATABASE()")
            active_database = cursor.fetchone()[0]

            print("Connected to database")
            print(f"Active database: {active_database}")
    finally:
        if cursor:
            cursor.close()
        db.close()
