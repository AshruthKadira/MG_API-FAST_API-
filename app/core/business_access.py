from contextlib import contextmanager
from uuid import UUID

from fastapi import HTTPException
from psycopg2 import Error, errors
from psycopg2.extras import RealDictCursor

from ...db import get_connection


@contextmanager
def business_cursor(business_id: UUID, user_id: UUID):
    try:
        with get_connection() as connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT id FROM public.business_members
                WHERE business_id = %s AND user_id = %s AND is_active
                FOR SHARE
            """, (str(business_id), str(user_id)))
            if not cursor.fetchone():
                raise HTTPException(403, "An active business membership is required")
            cursor.execute("SELECT set_config('mg.actor_id', %s, true)", (str(user_id),))
            yield cursor
    except errors.ExclusionViolation:
        raise HTTPException(409, "Attendance overlaps an existing session") from None
    except errors.UniqueViolation:
        raise HTTPException(409, "A record with these values already exists") from None
    except errors.ForeignKeyViolation:
        raise HTTPException(409, "A related record is invalid or still in use") from None
    except (errors.CheckViolation, errors.NotNullViolation):
        raise HTTPException(422, "The record violates a data constraint") from None
    except (Error, RuntimeError):
        raise HTTPException(503, "Business data unavailable") from None
