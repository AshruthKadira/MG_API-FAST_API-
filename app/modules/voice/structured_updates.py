"""Convert confirmed structured Sarvam outputs into existing audited business records."""

import ast
import json
from collections import Counter
from decimal import Decimal

from psycopg2 import DataError, IntegrityError
from pydantic import ValidationError

from .structured_models import UPDATE_ADAPTER, TransactionUpdate
from .structured_payments import apply_payment_context, create_payment, equal_value, target_payment
from .structured_records import (
    NeedsReview, create_assignment, create_attendance, create_client, create_event, create_project,
    create_reminder, update_milestone, update_project,
)


MAX_UPDATES = 200
MAX_OUTPUT_LENGTH = 128_000
HANDLERS = {
    "event": create_event,
    "project_progress": update_project,
    "milestone": update_milestone,
    "attendance": create_attendance,
    "assignment": create_assignment,
    "new_client": create_client,
    "new_project": create_project,
    "reminder": create_reminder,
    "new_transaction": create_payment,
}


def parse_updates(raw):
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        if len(raw) > MAX_OUTPUT_LENGTH:
            raise NeedsReview("Structured response exceeds the processing limit")
        value = raw.strip()
        if not value:
            return []
        if value.startswith("```"):
            lines = value.splitlines()
            if lines[0].strip() in {"```json", "```"} and lines[-1].strip() == "```":
                value = "\n".join(lines[1:-1])
        try:
            raw = json.loads(value, parse_float=Decimal)
        except (ValueError, RecursionError):
            # Sarvam may return a Python-style representation of an array instead of JSON.
            # Accept only literal data, never execute a provider-supplied expression.
            try:
                raw = ast.literal_eval(value)
            except (ValueError, SyntaxError, TypeError, RecursionError, MemoryError):
                raise NeedsReview("Structured extraction was not a valid data array") from None
    if isinstance(raw, dict) and set(raw) == {"actions"}:
        raw = raw["actions"]
    if not isinstance(raw, list) or len(raw) > MAX_UPDATES:
        raise NeedsReview("Structured extraction must contain at most 200 updates")
    return raw


def apply_updates(cursor, call, variables):
    results = []
    resolved_questions = set()
    try:
        raw = parse_updates(variables.get("structured_updates"))
    except NeedsReview as error:
        return [{"kind": "extraction", "status": "review", "reason": str(error)}], resolved_questions
    if not raw:
        return results, resolved_questions

    # Calls for the same business may return concurrently. Serialize voice writes while retaining
    # the existing per-call callback lock for retry idempotency.
    cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (f"voice:{call['business_id']}",))
    updates = []
    for index, item in enumerate(raw, start=1):
        try:
            action = UPDATE_ADAPTER.validate_python(item)
        except ValidationError as error:
            fields = [".".join(map(str, entry["loc"])) for entry in error.errors(include_input=False)]
            results.append({"position": index, "kind": "extraction", "status": "review",
                            "reason": f"Invalid structured fields: {', '.join(fields[:5])}"})
            continue
        if not action.confirmed:
            results.append({"position": index, "kind": action.kind, "status": "review",
                            "action": action.model_dump(mode="json"), "reason": "Owner did not confirm this update"})
            continue
        updates.append((index, action))
    # New client/project relationships may be referenced by later operational records in the same call.
    order = {"new_client": 0, "new_project": 1, "transaction_context": 2}
    updates.sort(key=lambda pair: (order.get(pair[1].kind, 3), pair[0]))
    # Conflicting structured answers to the same missing field must not select a winner
    # based on the provider's array order. Allow repeated equal answers.
    payment_targets = {}
    confirmed_fields = {}
    conflicts = set()
    for index, action in updates:
        if not isinstance(action, TransactionUpdate):
            continue
        try:
            ident, _, _ = target_payment(call, action)
        except NeedsReview:
            continue
        payment_targets[index] = ident
        for key, value in action.changes.model_dump(exclude_none=True).items():
            previous = confirmed_fields.setdefault((ident, key), value)
            if not equal_value(previous, value):
                conflicts.add(ident)
    touched = {}
    for index, action in updates:
        result = {"position": index, "kind": action.kind, "action": action.model_dump(mode="json")}
        if index in payment_targets and payment_targets[index] in conflicts:
            result.update(status="review", reason="Conflicting confirmed details for the same payment need reconciliation")
            results.append(result)
            continue
        cursor.execute("SAVEPOINT voice_update")
        try:
            if isinstance(action, TransactionUpdate):
                saved, question_ids = apply_payment_context(cursor, call, action, variables, touched)
                resolved_questions.update(question_ids)
            else:
                saved = HANDLERS[action.kind](cursor, call, action)
            result.update(saved)
        except (NeedsReview, ValidationError, IntegrityError, DataError) as error:
            cursor.execute("ROLLBACK TO SAVEPOINT voice_update")
            reason = str(error) if isinstance(error, NeedsReview) else "The update did not satisfy an existing business data rule"
            result.update(status="review", reason=reason)
        cursor.execute("RELEASE SAVEPOINT voice_update")
        results.append(result)
    results.sort(key=lambda result: result.get("position", 0))
    return results, resolved_questions


def results_summary(results):
    applied = Counter(record["table"].replace("_", " ") for result in results
                      if result["status"] in {"applied", "applied_with_review"} for record in result.get("records", []))
    sections = []
    if applied:
        sections.append("Saved to business records\n" + "\n".join(f"{count} {table}" for table, count in applied.items()))
    reviews = [result for result in results if result["status"] in {"review", "applied_with_review", "already_recorded_with_review"}]
    if reviews:
        sections.append("Needs review\n" + "\n".join(
            f"{result['kind'].replace('_', ' ')} — {result['reason']}" for result in reviews))
    if results and not applied and not reviews:
        sections.append("The confirmed structured records were already present.")
    return "\n\n".join(sections)
