import hmac
import os
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from psycopg2.extras import Json, RealDictCursor
from pydantic import BaseModel, Field

from ....db import get_connection
from ...core.business_access import business_cursor
from ...integrations.sarvam_voice import callback_token
from ..directories.router import User
from .agenda import EVENING_TOPICS, MORNING_TOPICS, NEW_CLIENT_TOPIC
from .structured_updates import apply_updates, results_summary
from .settings import VoiceSettings
from .worker import INDIA, dispatch_call, prepare_call


router = APIRouter(tags=["voice standups"])
TERMINAL = {"connected", "no_answer", "busy", "failed"}


class CallbackMetadata(BaseModel):
    call_id: UUID
    callback_token: str = Field(pattern=r"^[0-9a-f]{64}$")


class WebhookConfig(BaseModel):
    metadata: CallbackMetadata


class CallResult(BaseModel):
    attempt_id: str = Field(min_length=1, max_length=200)
    status: Literal["connected", "no_answer", "busy", "failed"]
    app_id: str
    app_version: int
    duration: float | None = Field(default=None, ge=0, le=86400)
    interaction_id: str | None = Field(default=None, max_length=200)
    final_agent_variables: dict | None = None
    webhook_config: WebhookConfig


def text_value(variables, key, size):
    value = variables.get(key)
    return value.strip()[:size] if isinstance(value, str) else ""


@router.post("/api/v1/voice/sarvam/callback")
def sarvam_result(result: CallResult):
    secret = os.getenv("VOICE_CALLBACK_SECRET", "")
    metadata = result.webhook_config.metadata
    if len(secret) < 32 or not hmac.compare_digest(
        callback_token(secret, metadata.call_id), metadata.callback_token
    ):
        raise HTTPException(401, "Invalid callback credentials")

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            SELECT * FROM mg_private.voice_standup_calls WHERE id=%s FOR UPDATE
        """, (str(metadata.call_id),))
        call = cursor.fetchone()
        if not call:
            raise HTTPException(404, "Call not found")
        if (call["app_id"] != result.app_id or call["app_version"] != result.app_version
                or (call["attempt_id"] and call["attempt_id"] != result.attempt_id)):
            raise HTTPException(409, "Call correlation failed")
        if call["status"] in TERMINAL:
            if call["attempt_id"] != result.attempt_id or call["status"] != result.status:
                raise HTTPException(409, "Call already finalized")
            return {"accepted": True}

        questions_answered = 0
        summary = None
        new_clients_answer = None
        structured_results = []
        variables = result.final_agent_variables or {}
        if result.status == "connected" and text_value(variables, "owner_confirmed", 10).lower() == "yes":
            cursor.execute("SELECT set_config('mg.voice_call_id', %s, true)", (str(call["id"]),))
            topics = MORNING_TOPICS if call["slot"] == "morning" else EVENING_TOPICS
            sections = []
            for key, label in topics.items():
                answer = text_value(variables, key, 8000)
                if answer and answer.lower() not in {"unknown", "skipped"}:
                    sections.append(f"{label}\n{answer}")
            if call["new_clients_due"]:
                answer = text_value(variables, "new_clients_answer", 4000)
                if answer and answer.lower() not in {"unknown", "skipped"}:
                    new_clients_answer = answer
                    sections.append(f"{NEW_CLIENT_TOPIC}\n{answer}")
            summary = "\n\n".join(sections) or text_value(variables, "standup_summary", 4000) or None
            unresolved = text_value(variables, "unresolved_details", 4000)
            if unresolved and unresolved.lower() not in {"none", "unknown", "skipped"}:
                summary = "\n\n".join(part for part in (summary, f"Unresolved details for review\n{unresolved}") if part)
            structured_results, resolved_questions = apply_updates(cursor, call, variables)
            questions_answered = len(resolved_questions)
            report = results_summary(structured_results)
            if report:
                summary = "\n\n".join(part for part in (summary, report) if part)
            for question in call["questions"]:
                if question["id"] in resolved_questions:
                    continue
                answer = text_value(variables, f"question_{question['position']}_answer", 200)
                if not answer or answer.lower() in {"unknown", "skipped"}:
                    continue
                context = Json({"voice_response": answer, "voice_call_id": str(call["id"])})
                cursor.execute("""
                    UPDATE public.ai_clarifications
                    SET context=context || %s::jsonb, updated_at=now()
                    WHERE id=%s AND business_id=%s AND status='pending'
                      AND updated_at=%s::timestamptz AND NOT (context ? 'voice_response')
                """, (context, question["id"], call["business_id"], question["updated_at"]))
                questions_answered += cursor.rowcount
        cursor.execute("""
            UPDATE mg_private.voice_standup_calls
            SET status=%s, attempt_id=%s, interaction_id=%s, duration_seconds=%s,
                summary=%s, new_clients_answer=%s, answered_count=%s, structured_results=%s,
                completed_at=now(), updated_at=now()
            WHERE id=%s
        """, (result.status, result.attempt_id, result.interaction_id, result.duration,
              summary, new_clients_answer, questions_answered, Json(structured_results), call["id"]))
    return {"accepted": True}


@router.get("/api/v1/businesses/{business_id}/voice-calls")
def voice_calls(business_id: UUID, user_id: User,
                limit: Annotated[int, Query(ge=1, le=100)] = 25,
                offset: Annotated[int, Query(ge=0)] = 0):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""
            SELECT id, call_date, slot, status, duration_seconds, answered_count, summary, structured_results
            FROM mg_private.voice_standup_calls WHERE business_id=%s
            ORDER BY call_date DESC, created_at DESC, id LIMIT %s OFFSET %s
        """, (str(business_id), limit, offset))
        return cursor.fetchall()


class StandupTrigger(BaseModel):
    slot: Literal["morning", "evening"]


@router.post("/api/v1/businesses/{business_id}/voice-calls/trigger", status_code=202)
def trigger_voice_call(business_id: UUID, user_id: User, trigger: StandupTrigger):
    with business_cursor(business_id, user_id) as cursor:
        if os.getenv("VOICE_STANDUP_ENABLED", "").lower() != "true":
            raise HTTPException(503, "Voice standups are disabled")
        try:
            config = VoiceSettings.from_environment()
        except ValueError:
            raise HTTPException(503, "Voice standup configuration is incomplete") from None
        if config.business_id != business_id:
            raise HTTPException(403, "Voice standups are unavailable for this business")
        call_date = datetime.now(INDIA).date()
        prepared = prepare_call(cursor, config, call_date, trigger.slot)
        if prepared is None:
            raise HTTPException(409, "A standup call already exists for this slot today")
    call, briefing = prepared
    status = dispatch_call(config, call, briefing)
    return {"id": call["id"], "call_date": call_date, "slot": trigger.slot, "status": status}
