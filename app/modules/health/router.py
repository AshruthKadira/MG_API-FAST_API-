from fastapi import APIRouter, HTTPException
from psycopg2 import Error

from ....db import get_connection

router = APIRouter(tags=["Health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness() -> dict[str, str]:
    try:
        with get_connection() as connection, connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except (Error, RuntimeError):
        raise HTTPException(503, "Database unavailable") from None
    return {"status": "ready"}
