import asyncio
import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from psycopg2.extras import Json, RealDictCursor
from requests import HTTPError

from ....db import get_connection
from ...integrations.sarvam_voice import place_call
from .agenda import build_briefing
from .settings import VoiceSettings


INDIA = timezone(timedelta(hours=5, minutes=30))
logger = logging.getLogger(__name__)


def due_slot(config, now):
    local = now.astimezone(INDIA)
    for slot, call_time in (("morning", config.morning_time), ("evening", config.evening_time)):
        scheduled = datetime.combine(local.date(), call_time, INDIA)
        if scheduled <= local < scheduled + timedelta(minutes=30):
            return local.date(), slot
    return None


def prepare_call(config, call_date, slot):
    business = str(config.business_id)
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            INSERT INTO mg_private.voice_standup_calls
                (business_id, call_date, slot, app_id, app_version, status)
            VALUES (%s, %s, %s, %s, %s, 'dispatching')
            ON CONFLICT (business_id, call_date, slot) DO NOTHING
            RETURNING *
        """, (business, call_date, slot, config.app_id, config.app_version))
        call = cursor.fetchone()
        if not call:
            return None

        transaction_refs = {}
        briefing, questions = build_briefing(cursor, business, call_date, slot, transaction_refs)
        cursor.execute("""
            UPDATE mg_private.voice_standup_calls
            SET questions=%s, new_clients_due=%s, transaction_refs=%s WHERE id=%s
        """, (Json([
            {key: question[key] for key in ("id", "position", "updated_at", "transaction_id", "transaction_updated_at", "payment_reference", "field_name")}
            for question in questions
        ]), briefing["new_clients_due"], Json(transaction_refs), call["id"]))
        return call, briefing


def record_dispatch(call_id, status, attempt_id=None):
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("""
            UPDATE mg_private.voice_standup_calls
            SET status=%s, attempt_id=COALESCE(attempt_id,%s), updated_at=now()
            WHERE id=%s AND status='dispatching'
        """, (status, attempt_id, call_id))


def run_due_call(config, now):
    # Never issue a second dial for an ambiguous or interrupted submission.
    with get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("""
            UPDATE mg_private.voice_standup_calls SET status='unknown', updated_at=now()
            WHERE business_id=%s AND status IN ('dispatching','submitted')
                AND updated_at < now() - interval '2 hours'
        """, (str(config.business_id),))
    due = due_slot(config, now)
    if due is None:
        return False
    prepared = prepare_call(config, *due)
    if prepared is None:
        return False
    call, briefing = prepared
    try:
        attempt_id = place_call(config, call, briefing)
    except HTTPError as error:
        # A rejected request is definite. Rate limits and server errors may be ambiguous.
        code = error.response.status_code if error.response is not None else 0
        record_dispatch(call["id"], "failed" if code in {400, 401, 403, 404, 422} else "unknown")
    except Exception:
        record_dispatch(call["id"], "unknown")
    else:
        record_dispatch(call["id"], "submitted", attempt_id)
    return True


async def process_voice_calls(stop, config):
    while not stop.is_set():
        try:
            await asyncio.to_thread(run_due_call, config, datetime.now(timezone.utc))
        except Exception as error:
            logger.warning("Voice scheduler unavailable (%s)", type(error).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=30)
        except TimeoutError:
            pass


@asynccontextmanager
async def voice_lifespan(app):
    if os.getenv("VOICE_STANDUP_ENABLED", "").lower() != "true":
        yield
        return
    try:
        config = VoiceSettings.from_environment()
    except ValueError:
        logger.error("Voice standup configuration is incomplete")
        yield
        return
    stop = asyncio.Event()
    task = asyncio.create_task(process_voice_calls(stop, config))
    try:
        yield
    finally:
        stop.set()
        await task
