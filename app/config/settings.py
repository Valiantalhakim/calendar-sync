from os import getenv

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    load_dotenv = None


if load_dotenv:
    load_dotenv()


class Settings:
    APP_NAME = getenv("APP_NAME", "Calendar Sync App")
    APP_ENV = getenv("APP_ENV", "development")

    DB_HOST = getenv("DB_HOST", "localhost")
    DB_PORT = int(getenv("DB_PORT", "3306"))
    DB_USER = getenv("DB_USER", "root")
    DB_PASSWORD = getenv("DB_PASSWORD", "")
    DB_NAME = getenv("DB_NAME", "calendar_sync")

    GOOGLE_CLIENT_ID = getenv("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = getenv("GOOGLE_CLIENT_SECRET", "")
    GOOGLE_REDIRECT_URI = getenv("GOOGLE_REDIRECT_URI", "")

    OUTLOOK_CLIENT_ID = getenv("OUTLOOK_CLIENT_ID", "")
    OUTLOOK_CLIENT_SECRET = getenv("OUTLOOK_CLIENT_SECRET", "")
    OUTLOOK_TENANT_ID = getenv("OUTLOOK_TENANT_ID", "")
    OUTLOOK_REDIRECT_URI = getenv("OUTLOOK_REDIRECT_URI", "")


settings = Settings()
