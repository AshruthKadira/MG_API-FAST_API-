from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from psycopg2 import Error
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel

from ....db import get_connection
from ...core.auth import current_user

router = APIRouter(prefix="/api/v1", tags=["Users"])


class Membership(BaseModel):
    id: UUID
    name: str
    role: Literal["owner", "admin"]


class Profile(BaseModel):
    id: UUID
    full_name: str
    memberships: list[Membership]


@router.get("/me")
def me(user_id: Annotated[UUID, Depends(current_user)]) -> Profile:
    try:
        with get_connection() as connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute("""
                SELECT p.full_name, b.id, b.name, m.role
                FROM public.user_profiles AS p
                JOIN public.business_members AS m ON m.user_id = p.id
                JOIN public.businesses AS b ON b.id = m.business_id
                WHERE p.id = %s AND m.is_active
                ORDER BY b.name, b.id
            """, (str(user_id),))
            rows = cursor.fetchall()
    except (Error, RuntimeError):
        raise HTTPException(503, "Profile unavailable") from None
    if not rows:
        raise HTTPException(403, "An active business membership is required")
    return Profile(
        id=user_id,
        full_name=rows[0]["full_name"],
        memberships=[Membership(id=row["id"], name=row["name"], role=row["role"]) for row in rows],
    )
