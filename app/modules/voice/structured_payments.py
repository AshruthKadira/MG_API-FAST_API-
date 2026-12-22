"""Apply confirmed payment context without guessing a ledger row or overwriting receipt evidence."""

from datetime import datetime, time, timezone
from decimal import Decimal

from fastapi.encoders import jsonable_encoder
from psycopg2 import sql
from psycopg2.extras import Json

from .structured_records import NeedsReview, append_description, lookup_entity, outcome, insert_record
from .structured_models import PaymentContext


PAYMENT_FIELDS = {
    "project": "project_id", "client": "client_id", "workforce": "workforce_id",
    "vendor": "vendor_id", "category": "category_id",
}


def payment_values(cursor, business, context, current=None):
    current = current or {}
    data = context.model_dump(exclude_none=True)
    values = {key: value for key, value in data.items() if key not in PAYMENT_FIELDS}
    for key, table in (("project", "projects"), ("client", "clients"), ("workforce", "workforce"), ("vendor", "vendors")):
        if key in data:
            row = lookup_entity(cursor, business, table, data[key])
            values[PAYMENT_FIELDS[key]] = row["id"]
            if key == "project":
                values["client_id"] = row["client_id"]
    if "project" in data and "client" in data:
        cursor.execute("SELECT client_id FROM public.projects WHERE business_id=%s AND id=%s",
                       (business, values["project_id"]))
        if cursor.fetchone()["client_id"] != values["client_id"]:
            raise NeedsReview("The reported project and client do not match")
    direction = values.get("transaction_type") or current.get("transaction_type")
    if "category" in data:
        cursor.execute("""SELECT id, transaction_type FROM public.transaction_categories WHERE business_id=%s
            AND is_active AND lower(btrim(name))=lower(btrim(%s))
            AND (%s::text IS NULL OR transaction_type=%s) ORDER BY id LIMIT 2 FOR KEY SHARE""",
            (business, data["category"], direction, direction))
        rows = cursor.fetchall()
        if len(rows) != 1:
            raise NeedsReview(f"No unique active payment category matches {data['category']!r} for the direction")
        values["category_id"] = rows[0]["id"]
        if not direction:
            values["transaction_type"] = rows[0]["transaction_type"]
    return values


def missing(value):
    return value is None or (isinstance(value, str) and not value.strip())


def equal_value(left, right):
    if isinstance(left, str) and isinstance(right, str):
        return left.strip().casefold() == right.strip().casefold()
    return left == right


def version(row):
    return row["updated_at"].isoformat() if row["updated_at"] is not None else None


def matches_version(current, expected):
    if expected is None:
        return current is None
    return current is not None and current == datetime.fromisoformat(expected)


def read_question(cursor, business, ref, *, lock=False):
    cursor.execute("""SELECT * FROM public.ai_clarifications WHERE business_id=%s AND id=%s
        AND entity_type='transactions_live'""" + (" FOR UPDATE" if lock else ""), (business, ref["id"]))
    question = cursor.fetchone()
    if (not question or question["status"] != "pending" or version(question) != ref["updated_at"]
            or "voice_response" in question["context"]):
        return None
    return question


def question_answer(variables, ref, field, action):
    answer = variables.get(f"question_{ref['position']}_answer")
    if isinstance(answer, str) and answer.strip() and answer.strip().lower() not in {"unknown", "skipped"}:
        return answer.strip()[:200]
    # Preserve the confirmed spoken/canonical value when the free-text answer is unavailable.
    key = next((key for key, mapped in PAYMENT_FIELDS.items() if mapped == field), field)
    value = getattr(action.changes, key, None)
    return str(value)[:200] if value is not None else None


def matches_reference(ref, expected):
    if not ref:
        return False
    if expected.amount is not None and (ref.get("amount") is None or Decimal(ref["amount"]) != expected.amount):
        return False
    if expected.counterparty is not None and not equal_value(ref.get("counterparty"), expected.counterparty):
        return False
    if expected.transaction_type is not None and ref.get("transaction_type") != expected.transaction_type:
        return False
    if expected.day is not None:
        if not ref.get("date_of_transaction"):
            return False
        recorded = datetime.fromisoformat(ref["date_of_transaction"])
        if recorded.date() != expected.day:
            return False
        if expected.time is not None and (recorded.hour, recorded.minute) != (expected.time.hour, expected.time.minute):
            return False
        if expected.time is not None and expected.time.second and recorded.second != expected.time.second:
            return False
    return True


def target_payment(call, action):
    if action.question_position is not None:
        question_ref = next((ref for ref in call["questions"] if ref["position"] == action.question_position), None)
        if not question_ref or "transaction_id" not in question_ref:
            raise NeedsReview("The numbered question has no matching call snapshot")
        return question_ref["transaction_id"], question_ref.get("transaction_updated_at"), question_ref
    if action.transaction_position is not None:
        ref = call.get("transaction_refs", {}).get(str(action.transaction_position))
        if not ref:
            raise NeedsReview("Payment position was not supplied in this call's briefing")
        return ref["id"], ref["updated_at"], None
    expected = action.payment_reference
    candidates = {ref["id"]: (ref["id"], ref["updated_at"], None)
                  for ref in call.get("transaction_refs", {}).values()
                  if matches_reference(ref.get("payment_reference"), expected)}
    raw_fields = {PAYMENT_FIELDS.get(key, key) for key in action.changes.model_dump(exclude_none=True)}
    for question_ref in call["questions"]:
        if ("transaction_id" in question_ref and raw_fields == {question_ref.get("field_name")} and
                matches_reference(question_ref.get("payment_reference"), expected)):
            ident = question_ref["transaction_id"]
            candidates.setdefault(ident, (ident, question_ref.get("transaction_updated_at"), question_ref))
    if len(candidates) != 1:
        raise NeedsReview("The recorded payment amount, counterparty or time do not identify one briefing payment")
    return next(iter(candidates.values()))


def apply_payment_context(cursor, call, action, variables, touched):
    business = call["business_id"]
    record_id, expected_version, question_ref = target_payment(call, action)
    cursor.execute("SELECT * FROM public.transactions_live WHERE business_id=%s AND id=%s FOR UPDATE",
                   (business, record_id))
    before = cursor.fetchone()
    if not before:
        raise NeedsReview("The payment is no longer in the business ledger")
    baseline = touched.get(record_id, before["updated_at"])
    if not matches_version(baseline, expected_version):
        raise NeedsReview("The payment changed after the briefing was prepared")

    raw_fields = {PAYMENT_FIELDS.get(key, key) for key in action.changes.model_dump(exclude_none=True)}
    if question_ref:
        question = read_question(cursor, business, question_ref, lock=True)
        if not question or question["entity_id"] != str(record_id):
            raise NeedsReview("The numbered question changed after the briefing")
        if raw_fields != {question["field_name"]}:
            raise NeedsReview("The structured answer does not match the numbered question's field")
    values = payment_values(cursor, business, action.changes, before)
    updates = {}
    for field, value in values.items():
        old = before[field]
        if field == "payment_method" and missing(old):
            old = before["upi_method"]
        if equal_value(old, value):
            continue
        if not missing(old):
            raise NeedsReview(f"The confirmed value conflicts with the existing {field}; review the correction")
        updates[field] = value
    if updates:
        assignments = sql.SQL(", ").join(sql.SQL("{}=%s").format(sql.Identifier(key)) for key in updates)
        cursor.execute(sql.SQL("""UPDATE public.transactions_live SET {}, classification_method='voice_agent', classified_at=now()
            WHERE business_id=%s AND id=%s RETURNING *""").format(assignments),
            (*updates.values(), business, record_id))
        after = cursor.fetchone()
    else:
        after = before

    resolved = []
    for ref in call["questions"]:
        if ref.get("transaction_id") != record_id:
            continue
        question = read_question(cursor, business, ref, lock=True)
        if not question or question["entity_id"] != str(record_id):
            continue
        field = question["field_name"]
        if field not in updates or missing(after[field]):
            continue
        if question["original_value"] is not None and jsonable_encoder(before[field]) != question["original_value"]:
            continue
        answer = question_answer(variables, ref, field, action)
        if not answer:
            # The project FK also derives a client; the resolved value itself is recorded accurately.
            answer = "Client derived from confirmed project" if field == "client_id" else "Confirmed during voice standup"
        cursor.execute("""UPDATE public.ai_clarifications SET status='resolved',answer=%s,resolved_value=%s,
            resolution_source='voice_agent',resolved_by=NULL,resolved_at=now(),updated_at=now(),
            context=context || %s::jsonb WHERE id=%s AND business_id=%s""",
            (answer, Json(jsonable_encoder(after[field])), Json({"voice_response": answer, "voice_call_id": str(call["id"])}),
             ref["id"], business))
        resolved.append(ref["id"])
    # The callback retains all acquired row locks until commit; subsequent confirmed fields in this
    # same call can update the row without mistaking our own write for a stale briefing.
    touched[record_id] = baseline
    return outcome("transactions_live", after, "applied" if updates else "already_recorded",
                   records=[{"table": "ai_clarifications", "id": qid} for qid in resolved]), resolved


def create_payment(cursor, call, action):
    if not action.unrecorded:
        raise NeedsReview("The payment was not explicitly confirmed as missing from the ledger")
    business = call["business_id"]
    day = action.day or call["call_date"]
    if day > call["call_date"]:
        raise NeedsReview("A future planned payment is not an actual ledger transaction")
    # Use the legacy ledger's India-local timestamp semantics. A date-only report is marked in notes.
    when = datetime.combine(day, action.time or time.min)
    cursor.execute("""SELECT id FROM public.transactions_live WHERE business_id=%s AND amount=%s
        AND (transaction_type=%s OR transaction_type IS NULL) AND date_of_transaction >= %s
        AND date_of_transaction < %s::date + 1 LIMIT 1""", (business, action.amount, action.transaction_type, day, day))
    if cursor.fetchone():
        raise NeedsReview("A same-day payment of this amount may already be recorded; reconcile before creating another")
    context = action.model_dump(include={"amount", "transaction_type", "category", "client", "project", "workforce",
                                         "vendor", "description", "notes", "payment_method"}, exclude_none=True)
    values = payment_values(cursor, business, PaymentContext.model_validate(context))
    values["notes"] = append_description(values.get("notes"),
        f"Reported counterparty: {action.counterparty}" if action.counterparty else None,
        "Time not provided" if action.time is None else None)
    values.update(date_of_transaction=when, source="voice_agent", classification_method="voice_agent",
                  classified_at=datetime.now(timezone.utc))
    if action.transaction_type == "money_out" and action.counterparty:
        values["receiver_name"] = action.counterparty
    return outcome("transactions_live", insert_record(cursor, business, "transactions_live", values))
