from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from psycopg2 import sql
from pydantic import Field

from ...core.business_access import business_cursor
from ..directories.router import User
from ..directories.schemas import Detail, Input, Money

router = APIRouter(prefix="/api/v1/businesses/{business_id}/transactions", tags=["ledger"])


class LedgerContext(Input):
    client_id: UUID | None = None
    project_id: UUID | None = None
    workforce_id: UUID | None = None
    vendor_id: UUID | None = None
    category_id: UUID | None = None
    transaction_type: Literal["money_in", "money_out"] | None = None
    notes: Detail | None = None
    description: Detail | None = None
    payment_method: Detail | None = None


class ManualEntry(LedgerContext):
    amount: Annotated[Money, Field(gt=0)]
    date_of_transaction: datetime
    transaction_type: Literal["money_in", "money_out"]


def update_context(cursor, business_id, record_id, user_id, values):
    if not values:
        raise HTTPException(422, "Select a field to update")
    if values.get("project_id") and "client_id" not in values:
        values["client_id"] = None  # The database derives it from the selected project.
    assignments = sql.SQL(", ").join(sql.SQL("{}=%s").format(sql.Identifier(key)) for key in values)
    cursor.execute(sql.SQL("""
        UPDATE public.transactions_live SET {}, classification_method='manual',
            classified_at=now(), verified_at=now(), verified_by=%s
        WHERE business_id=%s AND id=%s RETURNING *
    """).format(assignments), (*values.values(), str(user_id), str(business_id), record_id))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Transaction not found")
    return row


@router.get("")
def list_transactions(business_id: UUID, user_id: User, needs_context: bool = False,
                      limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""SELECT * FROM public.transactions_live WHERE business_id=%s
            AND (%s = false OR context_status <> 'complete') ORDER BY id DESC LIMIT %s OFFSET %s""",
            (str(business_id), needs_context, limit, offset))
        return cursor.fetchall()


@router.post("", status_code=201)
def create_manual(business_id: UUID, body: ManualEntry, user_id: User):
    if body.date_of_transaction.tzinfo is not None:
        raise HTTPException(422, "Supply the local business date and time")
    values = body.model_dump(mode="json")
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute(sql.SQL("""INSERT INTO public.transactions_live
            (business_id, created_by, source, verified_by, verified_at, classified_at, classification_method, {})
            VALUES (%s,%s,'manual',%s,now(),now(),'manual',{}) RETURNING *""").format(
                sql.SQL(", ").join(map(sql.Identifier, values)),
                sql.SQL(", ").join(sql.Placeholder() for _ in values)),
            (str(business_id), str(user_id), str(user_id), *values.values()))
        return cursor.fetchone()


@router.patch("/{transaction_id}")
def review(business_id: UUID, transaction_id: int, body: LedgerContext, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        return update_context(cursor, business_id, transaction_id, user_id, body.model_dump(mode="json", exclude_unset=True))
