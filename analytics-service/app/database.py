import os
from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


def get_database_url() -> str:
    if database_url := os.getenv("DATABASE_URL"):
        return database_url

    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    name = os.getenv("DB_NAME", "analytics")
    user = os.getenv("DB_USER", "analytics_user")
    password = os.getenv("DB_PASSWORD", "analytics_password")
    return f"postgresql://{user}:{password}@{host}:{port}/{name}"


@contextmanager
def get_connection() -> Iterator[psycopg.Connection]:
    connection = psycopg.connect(get_database_url(), row_factory=dict_row)
    try:
        yield connection
    finally:
        connection.close()
