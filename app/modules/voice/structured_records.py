"""Business-scoped matching and validated operational record writes for voice answers."""

from datetime import datetime, time, timedelta, timezone

from psycopg2 import sql

from ..directories import schemas


INDIA = timezone(timedelta(hours=5, minutes=30))


class NeedsReview(ValueError):
    pass


ENTITY_MATCHES = {
    "workforce": ("full_name", "workforce_aliases", "workforce_id"),
    "clients": ("name", "client_aliases", "client_id"),
    "vendors": ("name", "vendor_aliases", "vendor_id"),
    "projects": ("project_name", "project_aliases", "project_id"),
}

# Readable references distinguish people or companies sharing a full name without
# sending database IDs to the voice platform.
DIRECTORY_QUALIFIERS = {
    "workforce": ("specialization", "workforce_type"),
    "clients": ("city", "client_type"),
    "vendors": ("vendor_type",),
}


def directory_reference(table):
    fields = (ENTITY_MATCHES[table][0], *DIRECTORY_QUALIFIERS[table])
    return sql.SQL("concat_ws(' | ', {})").format(sql.SQL(", ").join(
        sql.SQL("NULLIF(btrim(t.{}), '')").format(sql.Identifier(field)) for field in fields))


def lookup_entity(cursor, business, table, name, *, required=True):
    if not name:
        return None
    name_field, alias_table, parent_field = ENTITY_MATCHES[table]
    canonical = [name_field, "project_code"] if table == "projects" else [name_field]
    match = sql.SQL(" OR ").join(
        sql.SQL("lower(btrim(t.{})) = lower(btrim(%s))").format(sql.Identifier(field))
        for field in canonical
    )
    parameters = [name] * len(canonical)
    if table in DIRECTORY_QUALIFIERS:
        match += sql.SQL(" OR lower({}) = lower(btrim(%s))").format(directory_reference(table))
        parameters.append(name)
    cursor.execute(sql.SQL("""
        SELECT t.* FROM {} t WHERE t.business_id=%s AND (
            {} OR EXISTS (SELECT 1 FROM {} a WHERE a.business_id=t.business_id
                AND a.{}=t.id AND a.is_verified AND lower(btrim(a.alias))=lower(btrim(%s))))
        ORDER BY t.id LIMIT 2 FOR KEY SHARE OF t
    """).format(sql.Identifier("public", table), match, sql.Identifier("public", alias_table),
                sql.Identifier(parent_field)), (business, *parameters, name))
    rows = cursor.fetchall()
    if not rows and table == "projects":
        # Localities and client names can identify a site, but only when they identify one
        # project in the business. Canonical project names/codes and verified project aliases win.
        cursor.execute("""
            SELECT p.* FROM public.projects p JOIN public.clients c
                ON c.id=p.client_id AND c.business_id=p.business_id
            WHERE p.business_id=%s AND (
                lower(btrim(p.area))=lower(btrim(%s)) OR lower(btrim(p.site_address))=lower(btrim(%s))
                OR lower(btrim(c.name))=lower(btrim(%s)) OR EXISTS (
                    SELECT 1 FROM public.client_aliases a WHERE a.business_id=p.business_id
                        AND a.client_id=c.id AND a.is_verified AND lower(btrim(a.alias))=lower(btrim(%s))))
            ORDER BY p.id LIMIT 2 FOR KEY SHARE OF p
        """, (business, name, name, name, name))
        rows = cursor.fetchall()
    if len(rows) > 1:
        raise NeedsReview(f"Multiple {table} records match {name!r}")
    if not rows and required:
        raise NeedsReview(f"No {table} record matches {name!r}")
    return rows[0] if rows else None


def related_entities(cursor, business, project_name, client_name):
    project = lookup_entity(cursor, business, "projects", project_name)
    client = lookup_entity(cursor, business, "clients", client_name)
    if project and client and project["client_id"] != client["id"]:
        raise NeedsReview("The reported project and client belong to different records")
    return (project["id"] if project else None,
            project["client_id"] if project else client["id"] if client else None)


def insert_record(cursor, business, table, values):
    values = {"business_id": business, **values}
    cursor.execute(sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        sql.Identifier("public", table), sql.SQL(", ").join(map(sql.Identifier, values)),
        sql.SQL(", ").join(sql.Placeholder() for _ in values)), tuple(values.values()))
    return cursor.fetchone()


def update_record(cursor, business, table, record_id, values):
    fields = sql.SQL(", ").join(sql.SQL("{}=%s").format(sql.Identifier(key)) for key in values)
    cursor.execute(sql.SQL("UPDATE {} SET {}, updated_at=now() WHERE business_id=%s AND id=%s RETURNING *")
                   .format(sql.Identifier("public", table), fields), (*values.values(), business, record_id))
    return cursor.fetchone()


def outcome(table, row, status="applied", *, records=None, review=None):
    return {"status": status, "records": [{"table": table, "id": str(row["id"])}] + (records or []),
            **({"reason": ". ".join(review), "status": status + "_with_review"} if review else {})}


def local_datetime(day, hour):
    return datetime.combine(day, hour or time.min, INDIA)


def append_description(*parts):
    text = "\n".join(part for part in parts if part and part.strip())
    if len(text) > 4000:
        raise NeedsReview("Reported details exceed the record's text limit")
    return text or None


def create_event(cursor, call, action):
    business = call["business_id"]
    review = []

    def optional_match(table, name):
        if not name:
            return None
        try:
            return lookup_entity(cursor, business, table, name)
        except NeedsReview as error:
            review.append(str(error))
            return None

    project_name = action.project
    if not project_name and action.event_type in {"planned_site_visit", "planned_work", "site_visit", "completed_work"}:
        project_name = action.location if action.location and len(action.location) <= 200 else None
    project = optional_match("projects", project_name)
    client = optional_match("clients", action.client)
    if project and client and project["client_id"] != client["id"]:
        raise NeedsReview("The reported project and client disagree")
    if action.event_type in {"planned_work", "planned_site_visit", "completed_work"} and not action.workers:
        raise NeedsReview("A worker activity needs explicitly named workers")
    workers = {}
    for name in action.workers:
        worker = optional_match("workforce", name)
        if worker:
            workers[worker["id"]] = worker

    day = action.day or call["call_date"]
    when = local_datetime(day, action.time)
    description = append_description(
        action.description, f"Location: {action.location}" if action.location else None,
        "Business owner" if action.owner_activity else None,
        "Time not provided" if action.time is None else None,
        f"Reported project: {action.project}" if action.project and not project else None,
        f"Reported client: {action.client}" if action.client and not client else None,
        f"Reported workers: {', '.join(action.workers)}" if review and action.workers else None,
        *review,
    )
    data = schemas.EventInput(title=action.title, event_type=action.event_type, event_date=when,
                              description=description, project_id=project["id"] if project else None,
                              client_id=project["client_id"] if project else client["id"] if client else None)
    participant_ids = sorted(workers)
    cursor.execute("""
        SELECT e.id FROM public.events e WHERE e.business_id=%s AND e.event_date=%s
            AND e.event_type=%s AND lower(btrim(e.title))=lower(btrim(%s))
            AND e.project_id IS NOT DISTINCT FROM %s::uuid AND e.client_id IS NOT DISTINCT FROM %s::uuid
            AND e.description IS NOT DISTINCT FROM %s
            AND ARRAY(SELECT ep.workforce_id::text FROM public.event_participants ep
                WHERE ep.business_id=e.business_id AND ep.event_id=e.id ORDER BY ep.workforce_id::text)=%s::text[]
        ORDER BY e.id LIMIT 1
    """, (business, when, data.event_type, data.title, str(data.project_id) if data.project_id else None,
          str(data.client_id) if data.client_id else None, description, participant_ids))
    row = cursor.fetchone()
    if row:
        return outcome("events", row, "already_recorded", review=review)
    row = insert_record(cursor, business, "events", data.model_dump(mode="json"))
    records = []
    role = ("planned_worker" if action.event_type in {"planned_site_visit", "planned_work"}
            else "performed_work" if action.event_type == "completed_work" else "participant")
    for worker_id in participant_ids:
        participant = schemas.ParticipantInput(event_id=row["id"], workforce_id=worker_id, participation_role=role)
        linked = insert_record(cursor, business, "event_participants", participant.model_dump(mode="json"))
        records.append({"table": "event_participants", "id": str(linked["id"])})
    return outcome("events", row, records=records, review=review)


def update_project(cursor, call, action):
    business = call["business_id"]
    project = lookup_entity(cursor, business, "projects", action.project)
    cursor.execute("SELECT * FROM public.projects WHERE business_id=%s AND id=%s FOR UPDATE", (business, project["id"]))
    project = cursor.fetchone()
    changes = {key: value for key, value in {
        "project_stage": action.stage, "expected_end_date": action.expected_end_date,
        "actual_end_date": action.actual_end_date,
    }.items() if value is not None and value != project[key]}
    if action.actual_end_date and (action.stage or project["project_stage"]) != "completed":
        raise NeedsReview("An actual end date requires a confirmed completed project")
    if action.progress or action.remaining_work:
        entry = append_description(f"Voice standup {call['call_date']}",
                                   f"Progress: {action.progress}" if action.progress else None,
                                   f"Remaining work: {action.remaining_work}" if action.remaining_work else None)
        if entry not in (project["notes"] or ""):
            changes["notes"] = append_description(project["notes"], entry)
    if not changes:
        return outcome("projects", project, "already_recorded")
    data = {key: project[key] for key in schemas.ProjectWrite.model_fields}
    schemas.ProjectWrite.model_validate({**data, **changes})
    return outcome("projects", update_record(cursor, business, "projects", project["id"], changes))


def update_milestone(cursor, call, action):
    business = call["business_id"]
    project = lookup_entity(cursor, business, "projects", action.project)
    cursor.execute("""SELECT * FROM public.project_milestones WHERE business_id=%s AND project_id=%s
        AND lower(btrim(title))=lower(btrim(%s)) ORDER BY id LIMIT 2 FOR UPDATE""",
        (business, project["id"], action.title))
    rows = cursor.fetchall()
    if len(rows) > 1:
        raise NeedsReview("Multiple matching project milestones")
    if not rows:
        if not action.is_new:
            raise NeedsReview("The milestone is not recorded and was not confirmed as new")
        data = schemas.ProjectMilestoneInput(project_id=project["id"], title=action.title,
                                             status=action.status or "pending", due_date=action.due_date,
                                             description=action.description)
        return outcome("project_milestones", insert_record(cursor, business, "project_milestones", data.model_dump(mode="json")))
    milestone = rows[0]
    changes = {key: value for key, value in {"status": action.status, "due_date": action.due_date,
                                            "description": action.description}.items()
               if value is not None and value != milestone[key]}
    if not changes:
        return outcome("project_milestones", milestone, "already_recorded")
    return outcome("project_milestones", update_record(cursor, business, "project_milestones", milestone["id"], changes))


def create_attendance(cursor, call, action):
    business = call["business_id"]
    worker = lookup_entity(cursor, business, "workforce", action.worker)
    project = lookup_entity(cursor, business, "projects", action.project)
    day = action.day or call["call_date"]
    if day > call["call_date"]:
        raise NeedsReview("Future planned work belongs in events, not attendance")
    if action.status in {"present", "half_day"} and not project:
        raise NeedsReview("Actual attendance requires a confirmed project")
    check_in = local_datetime(day, action.check_in) if action.check_in else None
    check_out = local_datetime(day, action.check_out) if action.check_out else None
    if check_out and (not check_in or check_out <= check_in):
        raise NeedsReview("The attendance end time is unclear")
    data = schemas.AttendanceInput(workforce_id=worker["id"], project_id=project["id"] if project else None,
                                  attendance_date=day, status=action.status, check_in=check_in,
                                  check_out=check_out, notes=action.notes)
    cursor.execute("""SELECT * FROM public.workforce_attendance WHERE business_id=%s AND workforce_id=%s
        AND attendance_date=%s ORDER BY id FOR UPDATE""", (business, worker["id"], day))
    for record in cursor.fetchall():
        if (record["project_id"] == (project["id"] if project else None) and record["status"] == action.status
                and record["check_in"] == check_in and record["check_out"] == check_out):
            return outcome("workforce_attendance", record, "already_recorded")
        if not (check_in and check_out and record["check_in"] and record["check_out"] and
                (check_in >= record["check_out"] or check_out <= record["check_in"])):
            raise NeedsReview("An existing attendance record may conflict; review it before changing attendance")
    return outcome("workforce_attendance", insert_record(cursor, business, "workforce_attendance", data.model_dump(mode="json")))


def create_assignment(cursor, call, action):
    business = call["business_id"]
    worker = lookup_entity(cursor, business, "workforce", action.worker)
    project = lookup_entity(cursor, business, "projects", action.project)
    day = action.assigned_date or call["call_date"]
    if action.end_date and action.end_date < day:
        raise NeedsReview("Assignment end date precedes the assigned date")
    cursor.execute("""SELECT * FROM public.project_assignments WHERE business_id=%s AND project_id=%s
        AND workforce_id=%s AND status IN ('assigned','active') AND lower(btrim(role))=lower(btrim(%s))
        AND (end_date IS NULL OR end_date >= %s) AND (%s::date IS NULL OR assigned_date <= %s::date)
        ORDER BY id LIMIT 1""", (business, project["id"], worker["id"], action.role, day, action.end_date, action.end_date))
    if row := cursor.fetchone():
        return outcome("project_assignments", row, "already_recorded")
    data = schemas.AssignmentInput(project_id=project["id"], workforce_id=worker["id"], role=action.role,
                                  assigned_date=day, end_date=action.end_date)
    return outcome("project_assignments", insert_record(cursor, business, "project_assignments", data.model_dump(mode="json")))


def create_client(cursor, call, action):
    if not action.newly_onboarded:
        raise NeedsReview("Client onboarding was not explicitly confirmed")
    business = call["business_id"]
    if existing := lookup_entity(cursor, business, "clients", action.name, required=False):
        return outcome("clients", existing, "already_recorded")
    data = schemas.ClientInput(name=action.name, phone=action.phone, email=action.email, city=action.city,
                               notes=action.notes, source="voice_agent")
    return outcome("clients", insert_record(cursor, business, "clients", data.model_dump(mode="json")))


def create_project(cursor, call, action):
    if not action.is_new:
        raise NeedsReview("Creation of the project was not explicitly confirmed")
    business = call["business_id"]
    client = lookup_entity(cursor, business, "clients", action.client)
    cursor.execute("""SELECT * FROM public.projects WHERE business_id=%s AND lower(btrim(project_code))=lower(btrim(%s))
        ORDER BY id LIMIT 2""", (business, action.code))
    rows = cursor.fetchall()
    if len(rows) > 1:
        raise NeedsReview("More than one project matches the provided code")
    if rows:
        existing = rows[0]
        if existing["client_id"] == client["id"] and existing["project_name"].casefold() == action.name.casefold():
            return outcome("projects", existing, "already_recorded")
        raise NeedsReview("The project code is already used by a different record")
    if lookup_entity(cursor, business, "projects", action.name, required=False):
        raise NeedsReview("The project name may refer to an existing project")
    data = schemas.ProjectWrite(client_id=client["id"], project_name=action.name, project_code=action.code,
                               project_stage=action.stage or "planning", area=action.area, city=action.city,
                               site_address=action.site_address, description=action.description)
    return outcome("projects", insert_record(cursor, business, "projects", data.model_dump(mode="json")))


def create_reminder(cursor, call, action):
    business = call["business_id"]
    project_id, client_id = related_entities(cursor, business, action.project, action.client)
    worker = lookup_entity(cursor, business, "workforce", action.worker)
    when = local_datetime(action.due_date, action.due_time)
    data = schemas.ReminderInput(title=action.title, due_date=when, description=append_description(
        action.description, "Time not provided" if action.due_time is None else None), priority=action.priority,
        project_id=project_id, client_id=client_id, workforce_id=worker["id"] if worker else None)
    cursor.execute("""SELECT id FROM public.reminders WHERE business_id=%s AND status='pending'
        AND lower(btrim(title))=lower(btrim(%s)) AND due_date=%s AND project_id IS NOT DISTINCT FROM %s::uuid
        AND client_id IS NOT DISTINCT FROM %s::uuid AND workforce_id IS NOT DISTINCT FROM %s::uuid
        ORDER BY id LIMIT 1""", (business, data.title, when, project_id, client_id, worker["id"] if worker else None))
    if row := cursor.fetchone():
        return outcome("reminders", row, "already_recorded")
    return outcome("reminders", insert_record(cursor, business, "reminders", data.model_dump(mode="json")))
