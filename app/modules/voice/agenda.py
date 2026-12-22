from datetime import timedelta


MORNING_TOPICS = {
    "worker_site_plans": "Planned site visits for every active worker",
    "owner_day_plan": "Owner's day plan",
}
EVENING_TOPICS = {
    "project_progress": "Status of every active project and remaining work",
    "completed_work": "Work completed today and by whom",
    "spending_notes": "Today's spending and missing expenses",
    "client_receipts": "Today's client receipts and missing payments",
}
NEW_CLIENT_TOPIC = "New clients onboarded"
EVENING_AGENDA = {
    "project_progress": EVENING_TOPICS["project_progress"],
    "completed_work": EVENING_TOPICS["completed_work"],
    "transaction_questions": "Fill missing context for today's payments and pending transaction questions",
    "spending_notes": EVENING_TOPICS["spending_notes"],
    "client_receipts": EVENING_TOPICS["client_receipts"],
}

# A category determines which entity links are needed; a project already determines its client.
MISSING_TRANSACTION_FIELDS = """
    array_remove(ARRAY[
        CASE WHEN t.amount IS NULL THEN 'amount' END,
        CASE WHEN t.transaction_type IS NULL THEN 'transaction_type' END,
        CASE WHEN t.category_id IS NULL THEN 'category_id' END,
        CASE WHEN c.requires_project AND t.project_id IS NULL THEN 'project_id' END,
        CASE WHEN c.requires_client AND NOT c.requires_project AND t.client_id IS NULL THEN 'client_id' END,
        CASE WHEN c.requires_workforce AND t.workforce_id IS NULL THEN 'workforce_id' END,
        CASE WHEN c.requires_vendor AND t.vendor_id IS NULL THEN 'vendor_id' END,
        CASE WHEN COALESCE(NULLIF(btrim(t.description), ''), NULLIF(btrim(t.message), ''),
                           NULLIF(btrim(t.notes), '')) IS NULL THEN 'description' END
    ], NULL)
"""


def workforce_roster(cursor, business, call_date):
    cursor.execute("""
        WITH current_sites AS (
            SELECT workforce_id, project_id FROM public.project_assignments
            WHERE business_id=%s AND status IN ('assigned','active')
                AND assigned_date <= %s AND (end_date IS NULL OR end_date >= %s)
            UNION
            SELECT workforce_id, project_id FROM public.contractor_engagements
            WHERE business_id=%s AND status='active'
                AND (start_date IS NULL OR start_date <= %s)
                AND (actual_end_date IS NULL OR actual_end_date >= %s)
        )
        SELECT w.full_name, w.workforce_type, w.specialization,
            ARRAY(SELECT a.alias FROM public.workforce_aliases a
                WHERE a.business_id=w.business_id AND a.workforce_id=w.id AND a.is_verified ORDER BY a.alias) AS verified_aliases,
            COALESCE(array_agg(DISTINCT p.project_name || ' (' || p.project_code || ')')
                FILTER (WHERE p.id IS NOT NULL), ARRAY[]::text[]) AS assigned_sites
        FROM public.workforce w
        LEFT JOIN current_sites s ON s.workforce_id=w.id
        LEFT JOIN public.projects p ON p.id=s.project_id AND p.business_id=w.business_id
            AND p.status='active'
        WHERE w.business_id=%s AND w.status='active'
        GROUP BY w.id, w.full_name, w.workforce_type ORDER BY w.full_name, w.id
    """, (business, call_date, call_date, business, call_date, call_date, business))
    return [dict(row) for row in cursor.fetchall()]


def active_projects(cursor, business):
    cursor.execute("""
        SELECT p.project_name, p.project_code, p.project_stage, p.area, p.city, p.project_type,
            c.name AS client_name,
            ARRAY(SELECT a.alias FROM public.project_aliases a
                WHERE a.business_id=p.business_id AND a.project_id=p.id AND a.is_verified ORDER BY a.alias) AS verified_aliases,
            COALESCE(jsonb_agg(jsonb_build_object('title', m.title, 'status', m.status)
                ORDER BY m.due_date, m.id) FILTER (WHERE m.id IS NOT NULL), '[]'::jsonb)
                AS open_milestones
        FROM public.projects p
        JOIN public.clients c ON c.id=p.client_id AND c.business_id=p.business_id
        LEFT JOIN public.project_milestones m ON m.project_id=p.id AND m.business_id=p.business_id
            AND m.status IN ('pending','in_progress')
        WHERE p.business_id=%s AND p.status='active'
        GROUP BY p.id, c.id
        ORDER BY p.project_name, p.id
    """, (business,))
    return [dict(row) for row in cursor.fetchall()]


def evening_cash(cursor, business, call_date):
    cursor.execute(f"""
        WITH today AS (
            SELECT t.id AS transaction_id, t.updated_at AS snapshot_updated_at,
                t.date_of_transaction, t.amount, t.transaction_type,
                t.receiver_name AS counterparty, t.message, t.description, t.notes,
                COALESCE(t.payment_method, t.upi_method) AS payment_method, t.context_status,
                cl.id AS client_id, cl.name AS client_name, p.project_name, p.project_code,
                p.area AS project_area, w.full_name AS workforce_name, v.name AS vendor_name,
                c.name AS category_name, {MISSING_TRANSACTION_FIELDS} AS missing_fields,
                ARRAY(SELECT DISTINCT q.field_name FROM public.ai_clarifications q
                    WHERE q.business_id=t.business_id AND q.entity_type='transactions_live'
                        AND q.entity_id=t.id::text AND q.status='pending'
                        AND q.context ? 'voice_response' ORDER BY q.field_name) AS answered_fields
            FROM public.transactions_live t
            LEFT JOIN public.transaction_categories c ON c.id=t.category_id AND c.business_id=t.business_id
            LEFT JOIN public.clients cl ON cl.id=t.client_id AND cl.business_id=t.business_id
            LEFT JOIN public.projects p ON p.id=t.project_id AND p.business_id=t.business_id
            LEFT JOIN public.workforce w ON w.id=t.workforce_id AND w.business_id=t.business_id
            LEFT JOIN public.vendors v ON v.id=t.vendor_id AND v.business_id=t.business_id
            WHERE t.business_id=%s AND t.date_of_transaction >= %s
                AND t.date_of_transaction < %s::date + 1
        ), receipts AS (
            SELECT client_name, sum(amount) AS amount FROM today
            WHERE transaction_type='money_in' GROUP BY client_id, client_name
        )
        SELECT COALESCE(sum(amount) FILTER (WHERE transaction_type='money_out'),0) AS recorded_spent,
            COALESCE(sum(amount) FILTER (WHERE transaction_type='money_in'),0) AS recorded_received,
            count(*) FILTER (WHERE context_status <> 'complete') AS incomplete_count,
            count(*) FILTER (WHERE transaction_type IS NULL) AS unknown_direction_count,
            count(*) FILTER (WHERE amount IS NULL) AS unknown_amount_count,
            COALESCE((SELECT jsonb_agg(jsonb_build_object('client_name',client_name,'amount',amount::text)
                ORDER BY client_name NULLS LAST) FROM receipts), '[]'::jsonb) AS receipts_by_client,
            COALESCE(jsonb_agg((to_jsonb(today) - 'client_id') || jsonb_build_object('amount',amount::text)
                ORDER BY date_of_transaction, transaction_id), '[]'::jsonb) AS today_transactions
        FROM today
    """, (business, call_date, call_date))
    cash = dict(cursor.fetchone())
    transactions = cash.pop("today_transactions")
    positions = {}
    for position, transaction in enumerate(transactions, start=1):
        positions[transaction.pop("transaction_id")] = {
            "position": position, "updated_at": transaction.pop("snapshot_updated_at"),
            "payment_reference": {key: transaction[key] for key in ("amount", "counterparty", "date_of_transaction", "transaction_type")},
        }
        transaction["position"] = position
    return cash, transactions, positions


def client_check(cursor, business, call_date):
    cursor.execute("""
        SELECT max(call_date) AS last_answer FROM mg_private.voice_standup_calls
        WHERE business_id=%s AND new_clients_answer IS NOT NULL AND call_date < %s
    """, (business, call_date))
    last_answer = cursor.fetchone()["last_answer"]
    due = last_answer is None or call_date >= last_answer + timedelta(days=3)
    clients = []
    if due:
        cursor.execute("""
            SELECT name FROM public.clients WHERE business_id=%s
                AND (created_at AT TIME ZONE 'Asia/Kolkata')::date BETWEEN %s AND %s
            ORDER BY name, id
        """, (business, last_answer or call_date - timedelta(days=2), call_date))
        clients = [row["name"] for row in cursor.fetchall()]
    return due, clients


def build_briefing(cursor, business, call_date, slot, transaction_refs=None):
    briefing = {
        "agenda": dict(MORNING_TOPICS if slot == "morning" else EVENING_AGENDA),
        "workforce": workforce_roster(cursor, business, call_date),
        "active_projects": active_projects(cursor, business),
        "new_clients_due": False,
    }
    if slot == "morning":
        cursor.execute("""
            SELECT title FROM public.reminders WHERE business_id=%s AND status='pending'
                AND (due_date AT TIME ZONE 'Asia/Kolkata')::date <= %s
            ORDER BY due_date, id LIMIT 5
        """, (business, call_date))
        briefing["due_reminders"] = [dict(row) for row in cursor.fetchall()]
        return briefing, []

    briefing["cash"], briefing["today_transactions"], payment_positions = evening_cash(cursor, business, call_date)
    if transaction_refs is not None:
        transaction_refs.update({str(value["position"]): {"id": key, "updated_at": value["updated_at"],
                                                           "payment_reference": value["payment_reference"]}
                                 for key, value in payment_positions.items()})
    cursor.execute(f"""
        SELECT q.id::text AS id, q.question, q.field_name, q.updated_at, t.id AS transaction_id,
            t.updated_at AS transaction_updated_at,
            t.date_of_transaction, t.amount, t.transaction_type, left(t.receiver_name, 120) AS counterparty,
            left(t.message, 240) AS message
        FROM public.ai_clarifications q
        JOIN public.transactions_live t ON t.id::text=q.entity_id AND t.business_id=q.business_id
        LEFT JOIN public.transaction_categories c ON c.id=t.category_id AND c.business_id=t.business_id
        WHERE q.business_id=%s AND q.status='pending' AND q.entity_type='transactions_live'
            AND NOT (q.context ? 'voice_response')
            AND (q.field_name = ANY({MISSING_TRANSACTION_FIELDS})
                OR (q.field_name='payment_method' AND COALESCE(NULLIF(btrim(t.payment_method), ''),
                    NULLIF(btrim(t.upi_method), '')) IS NULL)
                OR (q.field_name='notes' AND 'description'=ANY({MISSING_TRANSACTION_FIELDS})))
        ORDER BY (t.date_of_transaction::date=%s) DESC NULLS LAST,
            CASE q.priority WHEN 'high' THEN 0 WHEN 'normal' THEN 1 ELSE 2 END,
            q.created_at, q.id LIMIT 5
    """, (business, call_date))
    questions = [dict(row) for row in cursor.fetchall()]
    for index, question in enumerate(questions, start=1):
        question["position"] = index
        question["transaction_position"] = payment_positions.get(question["transaction_id"], {}).get("position")
        question["updated_at"] = question["updated_at"].isoformat()
        if question["transaction_updated_at"] is not None:
            question["transaction_updated_at"] = question["transaction_updated_at"].isoformat()
        question["payment_reference"] = {key: str(question[key]) if question[key] is not None else None
                                         for key in ("amount", "counterparty", "date_of_transaction", "transaction_type")}
    briefing["questions"] = [
        {key: value for key, value in question.items()
         if key not in {"id", "updated_at", "transaction_id", "transaction_updated_at", "payment_reference"}}
        for question in questions
    ]
    cursor.execute("""
        SELECT name, transaction_type, description, requires_client, requires_project, requires_workforce, requires_vendor
        FROM public.transaction_categories WHERE business_id=%s AND is_active ORDER BY transaction_type,name,id
    """, (business,))
    briefing["categories"] = [dict(row) for row in cursor.fetchall()]
    cursor.execute("SELECT name FROM public.clients WHERE business_id=%s AND status='active' ORDER BY name,id", (business,))
    briefing["clients"] = [row["name"] for row in cursor.fetchall()]
    cursor.execute("SELECT name FROM public.vendors WHERE business_id=%s AND status='active' ORDER BY name,id", (business,))
    briefing["vendors"] = [row["name"] for row in cursor.fetchall()]
    cursor.execute("""
        SELECT e.title, e.event_type, e.event_date, e.description, p.project_name, p.project_code,
            c.name AS client_name,
            ARRAY(SELECT w.full_name FROM public.event_participants ep
                JOIN public.workforce w ON w.id=ep.workforce_id AND w.business_id=ep.business_id
                WHERE ep.business_id=e.business_id AND ep.event_id=e.id ORDER BY w.full_name,w.id) AS workers
        FROM public.events e
        LEFT JOIN public.projects p ON p.id=e.project_id AND p.business_id=e.business_id
        LEFT JOIN public.clients c ON c.id=e.client_id AND c.business_id=e.business_id
        WHERE e.business_id=%s AND (e.event_date AT TIME ZONE 'Asia/Kolkata')::date=%s
        ORDER BY e.event_date, e.id
    """, (business, call_date))
    briefing["today_events"] = [dict(row) for row in cursor.fetchall()]
    cursor.execute("""
        SELECT w.full_name, p.project_name, p.project_code, a.status, a.check_in, a.check_out FROM public.workforce_attendance a
        JOIN public.workforce w ON w.id=a.workforce_id AND w.business_id=a.business_id
        LEFT JOIN public.projects p ON p.id=a.project_id AND p.business_id=a.business_id
        WHERE a.business_id=%s AND a.attendance_date=%s ORDER BY w.full_name, a.id
    """, (business, call_date))
    briefing["today_attendance"] = [dict(row) for row in cursor.fetchall()]
    due, clients = client_check(cursor, business, call_date)
    briefing["new_clients_due"] = due
    if due:
        briefing["agenda"]["new_clients_answer"] = NEW_CLIENT_TOPIC
        briefing["recent_client_records"] = clients
    return briefing, questions
