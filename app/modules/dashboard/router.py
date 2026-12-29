from typing import Literal
from uuid import UUID

from fastapi import APIRouter

from ...core.business_access import business_cursor
from ..directories.router import User
from .metrics import MetricsPeriod, business_metrics


router = APIRouter(prefix="/api/v1/businesses/{business_id}/dashboard", tags=["dashboard"])
Period = Literal["day", "week", "month", "quarter"]
PERIOD_STEPS = {"day": "1 day", "week": "1 week", "month": "1 month", "quarter": "3 months"}


@router.get("/metrics")
def metrics(business_id: UUID, user_id: User, period: MetricsPeriod = "month"):
    with business_cursor(business_id, user_id) as cursor:
        return business_metrics(cursor, business_id, period)


@router.get("")
def dashboard(business_id: UUID, user_id: User, period: Period = "week"):
    scope = {"business": str(business_id), "period": period, "step": PERIOD_STEPS[period]}
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute("""
            WITH today AS (SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date AS day)
            SELECT
                (SELECT count(*) FROM public.projects WHERE business_id=%(business)s AND status='active') AS projects,
                (SELECT count(*) FROM public.clients WHERE business_id=%(business)s AND status='active') AS clients,
                (SELECT count(*) FROM public.workforce WHERE business_id=%(business)s AND status='active') AS workforce,
                (SELECT count(*) FROM public.ai_clarifications WHERE business_id=%(business)s AND status='pending') AS questions,
                (SELECT count(*) FROM public.reminders WHERE business_id=%(business)s AND status='pending') AS reminders,
                count(*) FILTER (WHERE context_status <> 'complete') AS needs_context,
                coalesce(sum(amount) FILTER (WHERE context_status <> 'complete'), 0) AS needs_context_amount,
                coalesce(sum(amount) FILTER (WHERE transaction_type='money_in'
                    AND date_of_transaction >= day - 29 AND date_of_transaction < day + 1), 0) AS received,
                coalesce(sum(amount) FILTER (WHERE transaction_type='money_out'
                    AND date_of_transaction >= day - 29 AND date_of_transaction < day + 1), 0) AS spent
            FROM public.transactions_live CROSS JOIN today WHERE business_id=%(business)s
        """, scope)
        metrics = cursor.fetchone()
        cursor.execute("""
            WITH settings AS (
                SELECT date_trunc(%(period)s, now() AT TIME ZONE 'Asia/Kolkata') AS latest,
                    %(step)s::interval AS step
            ), buckets AS (
                SELECT generate_series(latest - 5 * step, latest, step) AS start_at, step FROM settings
            )
            SELECT start_at::date AS date,
                coalesce(sum(t.amount) FILTER (WHERE t.transaction_type='money_in'), 0) AS received,
                coalesce(sum(t.amount) FILTER (WHERE t.transaction_type='money_out'), 0) AS spent
            FROM buckets LEFT JOIN public.transactions_live t ON t.business_id=%(business)s
                AND t.date_of_transaction >= start_at AND t.date_of_transaction < start_at + step
                AND t.date_of_transaction < (now() AT TIME ZONE 'Asia/Kolkata')::date + 1
            GROUP BY start_at ORDER BY start_at
        """, scope)
        series = cursor.fetchall()
        cursor.execute("""
            SELECT p.id, p.project_name, p.project_code, p.project_stage, p.area, c.name AS client,
                cash.received, cash.spent, milestone.title AS next_milestone, milestone.due_date
            FROM (
                SELECT id, business_id, project_name, project_code, project_stage, area, client_id
                FROM public.projects WHERE business_id=%(business)s AND status='active'
                ORDER BY updated_at DESC, id LIMIT 5
            ) p
            JOIN public.clients c ON c.business_id=p.business_id AND c.id=p.client_id
            LEFT JOIN LATERAL (
                SELECT coalesce(sum(amount) FILTER (WHERE transaction_type='money_in'), 0) AS received,
                    coalesce(sum(amount) FILTER (WHERE transaction_type='money_out'), 0) AS spent
                FROM public.transactions_live WHERE business_id=p.business_id AND project_id=p.id
            ) cash ON true
            LEFT JOIN LATERAL (
                SELECT title, due_date FROM public.project_milestones
                WHERE business_id=p.business_id AND project_id=p.id AND status IN ('pending','in_progress')
                ORDER BY due_date NULLS LAST, id LIMIT 1
            ) milestone ON true
        """, scope)
        projects = cursor.fetchall()
        cursor.execute("""
            SELECT id, title, event_date FROM public.events
            WHERE business_id=%(business)s
                AND (event_date AT TIME ZONE 'Asia/Kolkata')::date = (now() AT TIME ZONE 'Asia/Kolkata')::date
            ORDER BY event_date DESC, id LIMIT 5
        """, scope)
        return {"metrics": metrics, "series": series, "projects": projects, "events": cursor.fetchall()}
