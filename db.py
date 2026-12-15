from contextlib import contextmanager

import psycopg2

from .config import settings


@contextmanager
def get_connection():
    dsn = settings.require_database_url()
    sslmode = settings.database_sslmode
    connection_options = {}
    if sslmode == "disable":
        target = psycopg2.extensions.parse_dsn(dsn)
        if target.get("host") not in {"127.0.0.1", "::1"} or {"hostaddr", "service"} & target.keys():
            raise RuntimeError("DATABASE_SSLMODE=disable requires an explicit loopback database address")
        connection_options["hostaddr"] = target["host"]
    elif sslmode != "require":
        raise RuntimeError("DATABASE_SSLMODE must be require or disable")
    connection = psycopg2.connect(
        dsn,
        connect_timeout=10,
        sslmode=sslmode,
        **connection_options,
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
