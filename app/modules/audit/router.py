from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from ...core.auth import current_user
from ...core.business_access import business_cursor

router = APIRouter(prefix="/api/v1/businesses/{business_id}/audit-logs", tags=["Audit logs"])


class AuditEntry(BaseModel):
    id: UUID
    business_id: UUID
    table_name: str
    record_id: str
    operation: Literal["INSERT", "UPDATE", "DELETE"]
    old_values: dict[str, Any] | None
    new_values: dict[str, Any] | None
    changed_columns: list[str]
    changed_by: UUID | None
    change_source: str
    changed_at: datetime


@router.get("")
def audit_history(
    business_id: UUID, user_id: Annotated[UUID, Depends(current_user)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[AuditEntry]:
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""
            SELECT id, business_id, table_name, record_id, operation, old_values, new_values,
                   changed_columns, changed_by, change_source, changed_at
            FROM public.audit_logs WHERE business_id = %s
            ORDER BY changed_at DESC, id DESC LIMIT %s OFFSET %s
        """, (str(business_id), limit, offset))
        return [AuditEntry.model_validate(row) for row in cursor.fetchall()]
