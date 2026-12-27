from decimal import Decimal
from typing import Literal, NamedTuple


MetricsPeriod = Literal["month", "quarter", "year"]


class Metric(NamedTuple):
    id: str
    label: str
    formula: str
    source: str
    unit: Literal["money", "percent", "count", "multiple"] = "money"


NORTH_STARS = (
    Metric("annual_net_profit", "Annual net profit", "Annual total income − annual total expenses, including income tax.",
           "Annual accounting income, expenses and taxes."),
    Metric("operating_cash_flow", "Operating cash flow", "Operating cash inflows − operating cash outflows.",
           "Reconciled cash records and an approved mapping of ledger categories to operating activities."),
    Metric("profitable_on_time_projects", "Profitable projects delivered on time",
           "Count of completed projects with positive profit and completion on or before the committed date.",
           "Recognized revenue, attributable incurred costs and the original committed date for each completed project.", "count"),
)

GROUPS = {
    "Financial": (
        Metric("revenue", "Company revenue", "Sum of recognized revenue from projects and services, excluding GST.",
               "Dated recognized revenue from the accounting source."),
        Metric("gross_profit", "Gross profit", "Recognized revenue − direct project costs.",
               "Recognized revenue and attributable direct costs, excluding recoverable GST."),
        Metric("net_profit", "Net profit", "Total income − total expenses, including income tax.",
               "Accounting income, expenses and taxes for the period."),
        Metric("gross_margin", "Gross profit margin", "Gross profit ÷ recognized revenue × 100.",
               "Gross profit and recognized revenue for the same period.", "percent"),
        Metric("net_margin", "Net profit margin", "Net profit ÷ recognized revenue × 100.",
               "Net profit and recognized revenue for the same period.", "percent"),
        Metric("site_profit", "Profit per site", "Site revenue − total attributable site costs.",
               "Recognized revenue and incurred costs allocated by site."),
        Metric("site_cost", "Cost per site", "Materials + labour + contractors + transportation + other attributable expenses.",
               "Incurred costs by site and cost type, with shared-cost allocations and GST recoverability."),
        Metric("average_project_value", "Average project value", "Total finalized contract value ÷ finalized contract count.",
               "Finalized contract IDs, dates and values. A project value can serve where one contract equals one project."),
        NORTH_STARS[1],
        Metric("revenue_per_employee", "Revenue per employee", "Company revenue ÷ average full-time-equivalent employees.",
               "Recognized revenue and effective-dated employee FTE for the period."),
        Metric("receivables", "Outstanding receivables", "Invoiced amount − applied payments − credit adjustments.",
               "Issued invoices, credit notes and receipt allocations as of the report date."),
        Metric("collection_efficiency", "Collection efficiency", "Payments applied to amounts due ÷ total amount due × 100.",
               "Invoice or installment due amounts and matched payments for the same due cohort.", "percent"),
    ),
    "Leading": (
        Metric("qualified_leads", "Qualified leads", "Count of leads meeting the qualification criteria.",
               "Lead records with qualification criteria and dates.", "count"),
        Metric("lead_conversion", "Lead conversion rate", "Converted leads ÷ qualified leads from the same cohort × 100.",
               "Dated lead qualification and conversion events linked to the same lead.", "percent"),
        Metric("weighted_pipeline", "Weighted project pipeline value", "Sum of expected project value × probability of conversion.",
               "Open opportunities with estimated value and dated probabilities."),
        Metric("cac", "Customer acquisition cost (CAC)", "Sales and marketing acquisition expenses ÷ new customers acquired.",
               "Acquisition expenses and new customers from a matched cohort."),
        Metric("workforce_utilization", "Workforce utilization", "Productive project hours ÷ available working hours × 100.",
               "Productive hours by project and scheduled available hours.", "percent"),
        Metric("on_time_milestones", "On-time milestone completion rate", "Milestones completed on time ÷ milestones due × 100.",
               "Recorded milestone due dates and completion dates in India time. Cancelled milestones are excluded.", "percent"),
        Metric("expected_profit", "Expected project profit", "Estimated project revenue − forecast project cost.",
               "Estimated project revenue and a dated cost forecast."),
        Metric("overdue_receivables", "Receivables overdue rate", "Overdue receivables ÷ total outstanding receivables × 100.",
               "Invoice due dates and balances after credits and matched payments as of the report date.", "percent"),
        Metric("project_capacity", "Project capacity utilization", "Assigned project capacity ÷ available project capacity × 100.",
               "Dated capacity and allocations in the same unit and resource pool.", "percent"),
    ),
    "Lagging": (
        Metric("revenue_growth", "Revenue growth", "(Current revenue − previous revenue) ÷ previous revenue × 100.",
               "Recognized revenue from comparable reporting periods.", "percent"),
        Metric("project_margin", "Project profit margin", "Project profit ÷ recognized project revenue × 100.",
               "Recognized revenue and attributable incurred costs by project.", "percent"),
        Metric("cost_overrun", "Project cost overrun", "(Actual cost − estimated cost) ÷ estimated cost × 100.",
               "Incurred project costs and the original project cost budget.", "percent"),
        Metric("time_overrun", "Project time overrun", "(Actual duration − estimated duration) ÷ estimated duration × 100.",
               "Planned start and end baselines plus actual start and finish dates.", "percent"),
        Metric("on_time_delivery", "On-time project delivery rate", "Projects completed on time ÷ completed projects × 100.",
               "Projects completed in the period, using their recorded expected and actual end dates.", "percent"),
        Metric("csat", "Customer satisfaction (CSAT)", "Satisfied customer responses ÷ total responses × 100.",
               "Customer survey responses and the agreed satisfaction threshold.", "percent"),
        Metric("referral_rate", "Referral rate", "New customers from referrals ÷ all new customers × 100.",
               "Verified referral sources and first-purchase dates.", "percent"),
        Metric("rework_cost", "Rework cost percentage", "Rework expenses ÷ total project cost × 100.",
               "Incurred project costs with a rework classification.", "percent"),
        Metric("roic", "Return on invested capital (ROIC)", "Net operating profit after tax ÷ average invested capital × 100.",
               "Operating profit, applicable tax and dated invested capital balances.", "percent"),
    ),
    "Long-term strategic": (
        Metric("clv", "Customer lifetime value (CLV)",
               "Average gross profit per project × expected lifetime projects per customer − retention and servicing costs.",
               "Customer-linked project gross profit, purchase history and lifetime and servicing assumptions."),
        Metric("clv_to_cac", "CLV-to-CAC ratio", "Customer lifetime value ÷ customer acquisition cost.",
               "Compatible customer lifetime value and acquisition cost cohorts.", "multiple"),
        Metric("founder_dependency", "Founder dependency", "Key decisions requiring founder involvement ÷ key decisions × 100.",
               "A structured record of key decisions and whether founder involvement was required.", "percent"),
        Metric("customer_concentration", "Customer concentration risk", "Largest client’s revenue ÷ total company revenue × 100.",
               "Recognized revenue by client for the period.", "percent"),
        Metric("repeat_customers", "Repeat customer rate", "Customers purchasing more than once ÷ all purchasing customers × 100.",
               "Complete qualifying purchase history linked to canonical customer IDs.", "percent"),
    ),
}


def percentage(on_time, total, empty_message, missing=0):
    coverage = f"{on_time} of {total} on time."
    if missing:
        return {"status": "needs_dates", "value": None,
                "note": f"{missing} of {total} completed projects need an expected end date."}
    if not total:
        return {"status": "no_records", "value": None, "note": empty_message}
    return {"status": "available", "value": round(Decimal(on_time) * 100 / total, 1), "note": coverage}


def business_metrics(cursor, business_id, period):
    cursor.execute("""
        WITH today AS (
            SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date AS end_date
        ), bounds AS (
            SELECT date_trunc(%(period)s, end_date::timestamp)::date AS start_date, end_date FROM today
        ), cash AS (
            SELECT sum(amount) FILTER (WHERE transaction_type = 'money_in' AND valid_amount) AS received,
                   sum(amount) FILTER (WHERE transaction_type = 'money_out' AND valid_amount) AS spent,
                   count(*) FILTER (WHERE NOT valid_amount OR transaction_type IS NULL) AS excluded
            FROM (
                SELECT amount, transaction_type,
                       (amount >= 0 AND amount < 'Infinity'::numeric) IS TRUE AS valid_amount
                FROM public.transactions_live CROSS JOIN bounds
                WHERE business_id = %(business)s
                  AND date_of_transaction >= bounds.start_date AND date_of_transaction < bounds.end_date + 1
            ) AS dated_transactions
        ), milestones AS (
            SELECT count(*) FILTER (WHERE due_date BETWEEN bounds.start_date AND bounds.end_date) AS due,
                   count(*) FILTER (WHERE due_date BETWEEN bounds.start_date AND bounds.end_date
                       AND status = 'completed'
                       AND (completed_at AT TIME ZONE 'Asia/Kolkata')::date <= due_date) AS on_time
            FROM public.project_milestones CROSS JOIN bounds
            WHERE business_id = %(business)s AND status <> 'cancelled'
        ), deliveries AS (
            SELECT count(*) FILTER (WHERE actual_end_date BETWEEN bounds.start_date AND bounds.end_date) AS completed,
                   count(*) FILTER (WHERE actual_end_date BETWEEN bounds.start_date AND bounds.end_date
                       AND actual_end_date <= expected_end_date) AS on_time,
                   count(*) FILTER (WHERE actual_end_date BETWEEN bounds.start_date AND bounds.end_date
                       AND expected_end_date IS NULL) AS missing_expected,
                   count(*) FILTER (WHERE actual_end_date IS NULL) AS undated
            FROM public.projects CROSS JOIN bounds
            WHERE business_id = %(business)s AND project_stage = 'completed'
        )
        SELECT bounds.*, cash.*, milestones.due, milestones.on_time AS milestones_on_time,
               deliveries.completed, deliveries.on_time AS projects_on_time,
               deliveries.missing_expected, deliveries.undated
        FROM bounds CROSS JOIN cash CROSS JOIN milestones CROSS JOIN deliveries
    """, {"business": str(business_id), "period": period})
    row = cursor.fetchone()

    delivery = percentage(row["projects_on_time"], row["completed"],
                          "No completed projects have an actual end date in this period.", row["missing_expected"])
    if row["undated"]:
        delivery["note"] += f" Completed projects with no actual end date: {row['undated']} (all time)."

    values = {
        "on_time_milestones": percentage(row["milestones_on_time"], row["due"], "No milestones were due in this period."),
        "on_time_delivery": delivery,
    }
    default = {"status": "needs_data", "value": None, "note": None}

    def metric_payload(metric):
        return {**metric._asdict(), **values.get(metric.id, default)}

    received, spent = row["received"], row["spent"]
    net = None if received is None and spent is None else (received or 0) - (spent or 0)
    return {
        "start_date": row["start_date"], "end_date": row["end_date"],
        "recorded_cash": {
            "net": None if net is None else format(net, "f"), "excluded": row["excluded"],
        },
        "north_stars": [metric_payload(metric) for metric in NORTH_STARS],
        "groups": [{"name": name, "metrics": [metric_payload(metric) for metric in metrics]}
                   for name, metrics in GROUPS.items()],
    }
