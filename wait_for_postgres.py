import os
import sys
import logging
from time import time, sleep
from urllib.parse import urlparse

import psycopg2

check_timeout = float(os.getenv("POSTGRES_CHECK_TIMEOUT", 30))
check_interval = float(os.getenv("POSTGRES_CHECK_INTERVAL", 1))
interval_unit = "second" if check_interval == 1 else "seconds"

logger = logging.getLogger()
logger.setLevel(logging.INFO)
logger.addHandler(logging.StreamHandler())


def connection_params():
    """Match Django: DATABASE_URL if it is a URL, otherwise the local defaults."""
    database_url = os.getenv("DATABASE_URL", "")
    if "://" in database_url:
        parsed = urlparse(database_url)
        password = parsed.password
        if password is None:
            password = os.getenv("POSTGRES_PASSWORD", "")
        return {
            "dbname": parsed.path.lstrip("/") or os.getenv("POSTGRES_DB", "postgres"),
            "user": parsed.username or os.getenv("POSTGRES_USER", "postgres"),
            "password": password,
            "host": parsed.hostname or "postgres",
            "port": parsed.port or int(os.getenv("POSTGRES_PORT", "5432")),
        }

    return {
        "dbname": os.getenv("POSTGRES_DB", "postgres"),
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
        "host": os.getenv("POSTGRES_HOST", "postgres"),
        "port": int(os.getenv("POSTGRES_PORT", "5432")),
    }


def pg_isready(dbname, user, password, host, port):
    started = time()
    last_error = None
    while time() - started < check_timeout:
        try:
            conn = psycopg2.connect(
                dbname=dbname,
                user=user,
                password=password,
                host=host,
                port=port,
                connect_timeout=5,
            )
            logger.info("Postgres is ready! ✨ 💅")
            conn.close()
            return True
        except psycopg2.OperationalError as exc:
            last_error = " ".join(str(exc).split())
            logger.info(
                "Postgres isn't ready: %s. Waiting for %s %s...",
                last_error,
                check_interval,
                interval_unit,
            )
            sleep(check_interval)

    logger.error(
        "We could not connect to Postgres at %s:%s/%s as %s within %s seconds. %s",
        host,
        port,
        dbname,
        user,
        check_timeout,
        last_error or "",
    )
    return False


if not pg_isready(**connection_params()):
    sys.exit(1)
