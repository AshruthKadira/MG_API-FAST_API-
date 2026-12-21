from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from psycopg2 import sql
from psycopg2.extras import Json
from pydantic import Field, JsonValue, ValidationError

from ...core.business_access import business_cursor
from ..directories import schemas
from ..directories.router import User
from ..ledger.router import LedgerContext, update_context

router = APIRouter(prefix="/api/v1/businesses/{business_id}/clarifications", tags=["agent questions"])

# Each adapter declares which operation an answer may perform. New agents share these adapters.
targets = {
    "projects": (schemas.ProjectWrite, {"area", "city", "location_url", "project_stage", "status"}),
    "workforce": (schemas.WorkforceInput, {"specialization", "status"}),
    "clients": (schemas.ClientInput, {"city", "status"}),
    "vendors": (schemas.VendorInput, {"vendor_type", "status"}),
    "project_milestones": (schemas.ProjectMilestoneInput, {"status", "due_date", "description"}),
    "workforce_attendance": (schemas.AttendanceInput, {"project_id", "status", "check_in", "check_out", "break_minutes"}),
    "project_assignments": (schemas.AssignmentInput, {"role", "end_date", "status"}),
    "contractor_engagements": (schemas.EngagementInput, {"expected_end_date", "actual_end_date", "work_description", "status"}),
    "employee_details": (schemas.EmployeeInput, {"designation", "employment_start_date"}),
    "contractor_details": (schemas.ContractorInput, {"work_category", "payment_basis"}),
    "events": (schemas.EventInput, {"event_type", "event_date", "description"}),
    "reminders": (schemas.ReminderInput, {"due_date", "priority", "status", "assigned_to"}),
    "transactions_live": (LedgerContext, set(LedgerContext.model_fields)),
}


class Question(schemas.Input):
    entity_type: schemas.Name
    entity_id: str = Field(min_length=1, max_length=64)
    field_name: schemas.Name
    question: schemas.Name
    context: dict[str, JsonValue] = Field(default_factory=dict)
    suggested_value: JsonValue = None
    confidence_score: float | None = Field(None, ge=0, le=1)
    agent_name: schemas.Name
    priority: Literal["low", "normal", "high"] = "normal"
    assigned_to: UUID | None = None


class Answer(schemas.Input):
    answer: schemas.Name
    resolved_value: JsonValue


def target_row(cursor, business_id, entity, raw_id, field):
    if entity not in targets or field not in targets[entity][1]:
        raise HTTPException(422, "Unsupported clarification target")
    try:
        record_id = int(raw_id) if entity == "transactions_live" else str(UUID(raw_id))
        if entity == "transactions_live" and not 0 < record_id <= 2147483647:
            raise ValueError
    except ValueError:
        raise HTTPException(422, "Invalid target identifier") from None
    cursor.execute(sql.SQL("SELECT * FROM {} WHERE business_id=%s AND id=%s FOR UPDATE")
                   .format(sql.Identifier("public", entity)), (str(business_id), record_id))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "Question target unavailable")
    return row


@router.get("/targets")
def target_fields(business_id: UUID, user_id: User):
    with business_cursor(business_id, user_id):
        return {entity: sorted(fields) for entity, (_, fields) in targets.items()}


@router.get("")
def questions(business_id: UUID, user_id: User, status: Literal["pending","resolved"] = "pending",
              limit: Annotated[int, Query(ge=1, le=100)] = 25, offset: Annotated[int, Query(ge=0)] = 0):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""SELECT *, context->>'voice_response' AS voice_response FROM public.ai_clarifications WHERE business_id=%s AND status=%s
            ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END,created_at,id
            LIMIT %s OFFSET %s""", (str(business_id), status, limit, offset))
        return cursor.fetchall()


@router.post("", status_code=201)
def ask(business_id: UUID, body: Question, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        row = target_row(cursor, business_id, body.entity_type, body.entity_id, body.field_name)
        values = body.model_dump(mode="json")
        values.update(entity_id=str(row["id"]), original_value=Json(jsonable_encoder(row[body.field_name])),
                      context=Json(body.context), suggested_value=Json(body.suggested_value))
        cursor.execute(sql.SQL("INSERT INTO public.ai_clarifications (business_id,{}) VALUES (%s,{}) RETURNING *")
                       .format(sql.SQL(", ").join(map(sql.Identifier, values)),
                               sql.SQL(", ").join(sql.Placeholder() for _ in values)), (str(business_id), *values.values()))
        return cursor.fetchone()


@router.post("/{question_id}/dismiss")
def dismiss(business_id: UUID, question_id: UUID, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""UPDATE public.ai_clarifications SET status='superseded', updated_at=now()
            WHERE business_id=%s AND id=%s AND status='pending' RETURNING *""",
            (str(business_id), str(question_id)))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(409, "Pending question unavailable")
        return row


@router.post("/{question_id}/resolve")
def resolve(business_id: UUID, question_id: UUID, body: Answer, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        key = (str(business_id), str(question_id))
        cursor.execute("SELECT * FROM public.ai_clarifications WHERE business_id=%s AND id=%s", key)
        question = cursor.fetchone()
        if not question:
            raise HTTPException(404, "Question not found")
        entity, field = question["entity_type"], question["field_name"]
        # Acquire target and then question in the same order as the queue worker.
        row = target_row(cursor, business_id, entity, question["entity_id"], field)
        cursor.execute("SELECT * FROM public.ai_clarifications WHERE business_id=%s AND id=%s FOR UPDATE", key)
        question = cursor.fetchone()
        if question["status"] == "superseded":
            raise HTTPException(409, "Question no longer applies")
        if question["status"] == "resolved":
            if question["answer"] == body.answer and question["resolved_value"] == body.resolved_value:
                return question
            raise HTTPException(409, "Question already resolved")
        if jsonable_encoder(row[field]) != question["original_value"]:
            raise HTTPException(409, "Target changed since this question was asked")
        schema = targets[entity][0]
        data = {key: row[key] for key in schema.model_fields}
        data[field] = body.resolved_value
        try:
            value = schema.model_validate(data).model_dump(mode="json")[field]
        except ValidationError:
            raise HTTPException(422, "Answer does not satisfy the target field rules") from None
        if question["agent_name"] == "ledger_review" and value is None:
            raise HTTPException(422, "Select a value to resolve this question")
        if entity == "transactions_live":
            update_context(cursor, business_id, row["id"], user_id, {field: value})
        else:
            cursor.execute(sql.SQL("UPDATE {} SET {}=%s, updated_at=now() WHERE business_id=%s AND id=%s")
                           .format(sql.Identifier("public", entity), sql.Identifier(field)),
                           (value, str(business_id), row["id"]))
        cursor.execute("""UPDATE public.ai_clarifications SET status='resolved', answer=%s, resolved_value=%s,
            resolved_by=%s, resolution_source='manual', resolved_at=now(), updated_at=now()
            WHERE id=%s RETURNING *""", (body.answer, Json(value), str(user_id), str(question_id)))
        return cursor.fetchone()
