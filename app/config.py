import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

# Charge .env à la racine du projet (avant lecture des variables)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql://", 1)
    return url


def _build_sqlalchemy_uri() -> str:
    database_url = os.environ.get("DATABASE_URL")
    if database_url:
        return _normalize_database_url(database_url)
    db_user = os.environ.get("POSTGRES_USER", "teunkal")
    db_password = os.environ.get("POSTGRES_PASSWORD", "teunkal_pass")
    db_host = os.environ.get("DB_HOST", "localhost")
    db_port = os.environ.get("DB_PORT", "5432")
    db_name = os.environ.get("POSTGRES_DB", "teunkal_db")
    return (
        f"postgresql://{quote_plus(db_user)}:{quote_plus(db_password)}"
        f"@{db_host}:{db_port}/{db_name}"
    )


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "teunkal-secret-key-change-in-prod")

    # PostgreSQL (variables utilisées si DATABASE_URL n'est pas défini)
    DB_USER = os.environ.get("POSTGRES_USER", "teunkal")
    DB_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "teunkal_pass")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "5432")
    DB_NAME = os.environ.get("POSTGRES_DB", "teunkal_db")

    SQLALCHEMY_DATABASE_URI = _build_sqlalchemy_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # API Keys
    YOUTUBE_API_KEY = os.environ.get("YOUTUBE_API_KEY", "")
    ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

    # Summaries per page
    PER_PAGE = 10
