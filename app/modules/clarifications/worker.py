import asyncio
import logging
from contextlib import asynccontextmanager

from psycopg2.extras import RealDictCursor

from ....config import settings
from ....db import get_connection


def reconcile_next():
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""SELECT j.transaction_id FROM mg_private.ledger_question_jobs j
            JOIN public.transactions_live t ON t.id=j.transaction_id
            ORDER BY j.queued_at LIMIT 1 FOR UPDATE OF t SKIP LOCKED""")
        job = cursor.fetchone()
        if not job:
            return False
        cursor.execute("""SELECT t.*, c.requires_client, c.requires_project, c.requires_workforce, c.requires_vendor
            FROM public.transactions_live t LEFT JOIN public.transaction_categories c
            ON c.business_id=t.business_id AND c.id=t.category_id WHERE t.id=%s""", (job["transaction_id"],))
        row = cursor.fetchone()
        required = ["category_id"] if not row["category_id"] else [
            field + "_id" for field in ("project","client","workforce","vendor")
            if row["requires_" + field] and not row[field + "_id"]
            and not (field == "client" and row["requires_project"])
        ]
        scope = (row["business_id"], str(row["id"]))
        cursor.execute("""UPDATE public.ai_clarifications SET status='superseded',updated_at=now()
            WHERE business_id=%s AND entity_id=%s AND entity_type='transactions_live'
            AND agent_name='ledger_review' AND status='pending' AND NOT (field_name=ANY(%s::text[]))""",
            (*scope, required))
        for field in required:
            label = field.removesuffix("_id")
            cursor.execute("""INSERT INTO public.ai_clarifications
                (business_id,entity_id,entity_type,field_name,question,agent_name,priority)
                VALUES (%s,%s,'transactions_live',%s,%s,'ledger_review','normal')
                ON CONFLICT DO NOTHING""", (*scope, field, f"Which {label} applies to transaction #{row['id']}?"))
        cursor.execute("DELETE FROM mg_private.ledger_question_jobs WHERE transaction_id=%s", (row["id"],))
    return True


async def process_questions(stop):
    while not stop.is_set():
        try:
            if await asyncio.to_thread(reconcile_next):
                continue
        except Exception as exc:
            logging.getLogger(__name__).warning("Question processing unavailable (%s)", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=5)
        except asyncio.TimeoutError:
            pass


@asynccontextmanager
async def question_lifespan(app):
    if not settings.ledger_questions_enabled:
        yield
        return
    stop = asyncio.Event()
    task = asyncio.create_task(process_questions(stop))
    try:
        yield
    finally:
        stop.set()
        await task
