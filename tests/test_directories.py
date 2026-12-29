from contextlib import closing
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import psycopg2
from psycopg2 import sql
import pytest
from fastapi.testclient import TestClient

from azure_app import app
from mg_receipt_api import db
from mg_receipt_api.app.core.auth import current_user


@pytest.fixture
def directories(monkeypatch):
    dsn = os.getenv("RECEIPT_TEST_ADMIN_DSN")
    if not dsn:
        pytest.skip("Set RECEIPT_TEST_ADMIN_DSN for PostgreSQL integration tests")
    assert psycopg2.extensions.parse_dsn(dsn)["host"] in ("127.0.0.1", "::1")
    name = "directories_test_" + uuid4().hex
    owner, admin, outsider, business, other_business = (uuid4() for _ in range(5))
    migrations = Path(__file__).resolve().parents[1] / "supabase/migrations"
    with closing(psycopg2.connect(dsn)) as setup_admin, setup_admin.cursor() as setup_cursor:
        setup_admin.autocommit = True
        setup_cursor.execute(sql.SQL("CREATE DATABASE {} WITH TEMPLATE template0 ENCODING 'UTF8'").format(sql.Identifier(name)))
        test_dsn = psycopg2.extensions.make_dsn(dsn, dbname=name)
        try:
            with closing(psycopg2.connect(test_dsn)) as conn, conn, conn.cursor() as cursor:
                cursor.execute("""
                    CREATE SCHEMA auth;
                    CREATE TABLE auth.users (id uuid PRIMARY KEY);
                    CREATE FUNCTION auth.uid() RETURNS uuid LANGUAGE sql STABLE AS
                        $$ SELECT current_setting('request.jwt.claim.sub', true)::uuid $$;
                    DO $$ BEGIN
                        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'anon') THEN
                            CREATE ROLE anon NOLOGIN;
                        END IF;
                        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'authenticated') THEN
                            CREATE ROLE authenticated NOLOGIN;
                        END IF;
                    END $$;
                    GRANT USAGE ON SCHEMA auth TO authenticated;
                """)
                ledger = migrations.parents[1] / "dev/local/legacy-ledger.sql"
                cursor.execute(ledger.read_text(encoding="utf-8"))
                for migration in sorted(migrations.glob("*.sql")):
                    cursor.execute(migration.read_text(encoding="utf-8"))
                cursor.executemany("INSERT INTO auth.users VALUES (%s)", [(str(id),) for id in (owner, admin, outsider)])
                cursor.execute("INSERT INTO public.user_profiles (id, full_name) SELECT id, 'Test user' FROM auth.users")
                cursor.executemany("INSERT INTO public.businesses (id, name) VALUES (%s, 'Test business')",
                                   [(str(id),) for id in (business, other_business)])
                cursor.executemany("INSERT INTO public.business_members (business_id, user_id, role) VALUES (%s, %s, %s)", [
                    (str(business), str(owner), "owner"), (str(business), str(admin), "admin"),
                    (str(other_business), str(outsider), "admin"),
                ])
            monkeypatch.setattr(db, "settings", SimpleNamespace(
                require_database_url=lambda: test_dsn, database_sslmode="disable",
            ))
            # This suite tests directory requests without starting the receipt worker.
            with closing(TestClient(app)) as api:
                yield api, str(business), str(other_business), owner, admin, outsider
        finally:
            app.dependency_overrides.pop(current_user, None)
            setup_cursor.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


def test_dashboard_uses_business_scoped_records(directories):
    api, business, other, owner, admin, outsider = directories
    local_time = datetime.now(timezone(timedelta(minutes=330))).replace(tzinfo=None).isoformat()
    base = f"/api/v1/businesses/{business}"
    api.app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(f"{base}/dashboard").status_code == 403
    assert api.post(f"/api/v1/businesses/{other}/transactions", json={
        "amount": 2000, "transaction_type": "money_in", "date_of_transaction": local_time,
    }).status_code == 201
    api.app.dependency_overrides[current_user] = lambda: owner
    client = api.post(f"{base}/clients", json={"name": "Dashboard client"}).json()
    project = api.post(f"{base}/projects", json={
        "project_name": "Dashboard project", "project_code": "D01", "client_id": client["id"],
    }).json()
    for direction, amount in (("money_in", 125), ("money_out", 25)):
        assert api.post(f"{base}/transactions", json={
            "amount": amount, "transaction_type": direction, "date_of_transaction": local_time,
            "project_id": project["id"],
        }).status_code == 201
    api.app.dependency_overrides[current_user] = lambda: admin
    response = api.get(f"{base}/dashboard", params={"period": "day"})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["metrics"]["received"] == 125
    assert data["metrics"]["spent"] == 25
    assert data["metrics"]["projects"] == data["metrics"]["clients"] == 1
    assert data["metrics"]["needs_context"] == 2
    assert len(data["series"]) == 6
    assert data["series"][-1]["received"] == 125
    assert data["projects"][0]["project_name"] == "Dashboard project"
    assert data["projects"][0]["received"] == 125


def test_business_metrics_use_recorded_dates_and_keep_missing_inputs_unavailable(directories):
    api, business, other, owner, _, outsider = directories
    endpoint = f"/api/v1/businesses/{business}/dashboard/metrics?period=year"
    api.app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(endpoint).status_code == 403

    api.app.dependency_overrides[current_user] = lambda: owner
    response = api.get(endpoint)
    assert response.status_code == 200, response.text
    empty = response.json()
    assert empty["recorded_cash"] == {"net": None, "excluded": 0}
    assert all(metric["value"] is None for metric in empty["north_stars"])
    assert sum(len(group["metrics"]) for group in empty["groups"]) == 35
    with db.get_connection() as conn, conn.cursor() as cursor:
        for account in (business, other):
            cursor.execute("""
                INSERT INTO public.clients (business_id, name) VALUES (%s, 'Test client')
                RETURNING id
            """, (account,))
            client, = cursor.fetchone()
            cursor.execute("""
                INSERT INTO public.projects
                    (business_id, client_id, project_code, project_name, project_stage, expected_end_date, actual_end_date)
                SELECT %s, %s, 'SITE', 'Test site', 'completed', today - 1, today
                FROM (SELECT (now() AT TIME ZONE 'Asia/Kolkata')::date AS today) AS dates
                RETURNING id
            """, (account, client))
            project, = cursor.fetchone()
            cursor.execute("""
                INSERT INTO public.project_milestones (business_id, project_id, title, status, due_date)
                SELECT %s, %s, states.status, states.status, (now() AT TIME ZONE 'Asia/Kolkata')::date
                FROM (VALUES ('completed'), ('pending'), ('cancelled')) AS states(status)
            """, (account, project))
        cursor.execute("""
            INSERT INTO public.transactions_live (business_id, transaction_type, amount, date_of_transaction)
            SELECT %s::uuid, rows.direction, rows.amount, (now() AT TIME ZONE 'Asia/Kolkata')::date + rows.day_offset
            FROM (VALUES ('money_in', 40.25, 0), ('money_out', 40.25, 0), (NULL, 999, 0),
                         ('money_in', 100, 1)) AS rows(direction, amount, day_offset)
            UNION ALL
            SELECT %s::uuid, 'money_in', 500, (now() AT TIME ZONE 'Asia/Kolkata')::date
        """, (business, other))

    result = api.get(endpoint)
    assert result.status_code == 200, result.text
    report = result.json()
    values = {metric["id"]: metric for group in report["groups"] for metric in group["metrics"]}
    assert report["recorded_cash"] == {"net": "0.00", "excluded": 1}
    assert values["on_time_milestones"]["value"] == 50
    assert values["on_time_milestones"]["note"] == "1 of 2 on time."
    assert values["on_time_delivery"]["status"] == "available"
    assert values["on_time_delivery"]["value"] == 0
    assert values["operating_cash_flow"]["status"] == "needs_data"

    with db.get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("UPDATE public.projects SET expected_end_date=NULL WHERE business_id=%s", (business,))
    updated = api.get(endpoint).json()
    delivery, = (metric for group in updated["groups"] for metric in group["metrics"] if metric["id"] == "on_time_delivery")
    assert delivery["status"] == "needs_dates"
    assert delivery["value"] is None


def test_business_crud_and_relationships(directories):
    api, business, other, owner, admin, outsider = directories
    base = f"/api/v1/businesses/{business}"
    other_base = f"/api/v1/businesses/{other}"
    app.dependency_overrides[current_user] = lambda: outsider
    foreign_client = api.post(f"{other_base}/clients", json={"name": "Other"}).json()["id"]
    assert api.get(f"{base}/clients").status_code == 403

    app.dependency_overrides[current_user] = lambda: owner
    assert api.post(f"{base}/clients", json={"name": "Client", "status": "lead"}).status_code == 422
    client = api.post(f"{base}/clients", json={"name": "Client", "phone": "redacted"}).json()
    assert api.get(f"{base}/clients", params={"q": "LIE", "status": "active"}).json() == [client]
    contact_url = f"{base}/client-contacts"
    alias_url = f"{base}/client-aliases"
    assert api.post(contact_url, json={"client_id": foreign_client, "name": "Other Contact"}).status_code == 409
    contact = api.post(contact_url, json={"client_id": client["id"], "name": "Test Contact"}).json()
    alias = api.post(alias_url, json={"client_id": client["id"], "alias": "Test Alias"}).json()
    assert alias["is_verified"] is False
    assert api.post(alias_url, json={"client_id": client["id"], "alias": "TEST ALIAS"}).status_code == 409
    assert api.post(f"{base}/projects", json={
        "client_id": foreign_client, "project_name": "Project", "project_code": "P01",
    }).status_code == 409
    project = api.post(f"{base}/projects", json={
        "client_id": client["id"], "project_name": "Project", "project_code": "P01",
    }).json()
    employee = api.post(f"{base}/workforce", json={"full_name": "Employee", "workforce_type": "employee"}).json()

    app.dependency_overrides[current_user] = lambda: admin
    assert api.get(contact_url, params={"client_id": client["id"]}).json() == [contact]
    assert api.put(f"{alias_url}/{alias['id']}", json={
        "client_id": client["id"], "alias": "Test Alias", "is_verified": True,
    }).json()["is_verified"] is True
    client_url = f"{base}/clients/{client['id']}"
    assert api.get(client_url).status_code == 200
    assert api.get(f"{base}/clients/{foreign_client}").status_code == 404
    assert api.put(client_url, json={"name": "Client updated", "status": "inactive"}).json()["status"] == "inactive"
    assert api.delete(client_url).status_code == 409
    contractor = api.post(f"{base}/workforce", json={"full_name": "Contractor", "workforce_type": "contractor"}).json()
    request = {"project_id": project["id"], "workforce_id": employee["id"], "agreed_amount": "500.00"}
    assert api.post(f"{base}/contractor-engagements", json=request).status_code == 409
    request["workforce_id"] = contractor["id"]
    agreement = api.post(f"{base}/contractor-engagements", json=request)
    assert agreement.status_code == 201, agreement.text
    assert api.post(f"{base}/contractor-engagements", json=request).status_code == 409
    assert api.delete(f"{base}/contractor-engagements/{agreement.json()['id']}").status_code == 204
    history = api.get(f"{base}/audit-logs")
    assert history.status_code == 200, history.text
    assert all(entry["business_id"] == business for entry in history.json())
    assert {entry["operation"] for entry in history.json()} == {"INSERT", "UPDATE", "DELETE"}
    assert api.get(f"{other_base}/audit-logs").status_code == 403
    with db.get_connection() as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT changed_by, old_values, new_values FROM public.audit_logs
            WHERE record_id = %s AND operation = 'UPDATE'
        """, (client["id"],))
        actor, old, new = cursor.fetchone()
        assert actor == str(admin)
        assert old["status"] == "active" and new["status"] == "inactive"
        assert "phone" not in old
        cursor.execute("SET LOCAL ROLE authenticated")
        cursor.execute("SELECT set_config('request.jwt.claim.sub', %s, true)", (str(admin),))
        cursor.execute("SELECT business_id FROM public.clients")
        assert cursor.fetchall() == [(business,)]
        cursor.execute("SELECT DISTINCT business_id FROM public.audit_logs")
        assert cursor.fetchall() == [(business,)]
        with pytest.raises(psycopg2.errors.InsufficientPrivilege):
            cursor.execute("DELETE FROM public.audit_logs")
        connection.rollback()


def test_vendor_aliases_are_tenant_scoped(directories):
    api, business, other, owner, admin, outsider = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: outsider
    foreign_vendor = api.post(f"/api/v1/businesses/{other}/vendors", json={"name": "Other Vendor"}).json()
    app.dependency_overrides[current_user] = lambda: owner
    vendor = api.post(f"{base}/vendors", json={"name": "Test Supplier"}).json()
    app.dependency_overrides[current_user] = lambda: admin
    assert api.post(f"{base}/vendor-aliases", json={"vendor_id": foreign_vendor["id"], "alias": "Foreign"}).status_code == 409
    alias = api.post(f"{base}/vendor-aliases", json={"vendor_id": vendor["id"], "alias": "Test Alias"}).json()
    assert api.get(f"{base}/vendor-aliases", params={"vendor_id": vendor["id"]}).json() == [alias]
    assert api.get(f"{base}/vendors/{foreign_vendor['id']}").status_code == 404
    assert api.delete(f"{base}/vendor-aliases/{alias['id']}").status_code == 204
    assert api.delete(f"{base}/vendors/{vendor['id']}").status_code == 204


def test_project_milestones_and_aliases(directories):
    api, business, other, owner, admin, outsider = directories
    base = f"/api/v1/businesses/{business}"

    def create_project(scope, code):
        client = api.post(f"{scope}/clients", json={"name": "Test Client"}).json()
        response = api.post(f"{scope}/projects", json={
            "client_id": client["id"], "project_name": "Test Project", "project_code": code,
        })
        assert response.status_code == 201, response.text
        return response.json()["id"]

    app.dependency_overrides[current_user] = lambda: outsider
    foreign_project = create_project(f"/api/v1/businesses/{other}", "OTHER")
    app.dependency_overrides[current_user] = lambda: owner
    project = create_project(base, "LOCAL")
    milestones = f"{base}/project-milestones"
    aliases = f"{base}/project-aliases"
    assert api.post(milestones, json={"project_id": foreign_project, "title": "Foreign"}).status_code == 409
    assert api.post(aliases, json={"project_id": foreign_project, "alias": "Foreign"}).status_code == 409
    milestone_input = {"project_id": project, "title": "Site visit", "due_date": "2026-12-20"}
    response = api.post(milestones, json=milestone_input)
    assert response.status_code == 201, response.text
    milestone = response.json()
    assert milestone["status"] == "pending" and milestone["completed_at"] is None
    alias_input = {"project_id": project, "alias": "Site North", "alias_type": "location"}
    alias = api.post(aliases, json=alias_input).json()
    assert alias["is_verified"] is False

    app.dependency_overrides[current_user] = lambda: admin
    assert api.get(milestones, params={"project_id": project, "status": "pending"}).json() == [milestone]
    milestone_url = f"{milestones}/{milestone['id']}"
    completed = api.put(milestone_url, json=milestone_input | {"status": "completed"}).json()
    assert completed["completed_at"] is not None
    edit = api.put(milestone_url, json=milestone_input | {"status": "completed", "title": "Site inspection"}).json()
    assert edit["completed_at"] == completed["completed_at"]
    assert api.put(milestone_url, json=milestone_input | {"status": "in_progress"}).json()["completed_at"] is None

    assert api.post(aliases, json=alias_input | {"alias": "SITE NORTH"}).status_code == 409
    alias_url = f"{aliases}/{alias['id']}"
    verified = api.put(alias_url, json=alias_input | {"is_verified": True}).json()
    assert verified["is_verified"] is True
    assert api.get(aliases, params={"project_id": project}).json() == [verified]
    assert api.delete(f"{base}/projects/{project}").status_code == 409
    assert api.delete(alias_url).status_code == 204
    assert api.delete(milestone_url).status_code == 204
    assert api.delete(f"{base}/projects/{project}").status_code == 204


def test_site_operations_and_attendance(directories):
    api, business, other, owner, admin, outsider = directories
    app.dependency_overrides[current_user] = lambda: owner
    base = f"/api/v1/businesses/{business}"
    client = api.post(base+"/clients", json={"name":"Sample"}).json()["id"]
    site = {"client_id":client,"project_code":"SITE","project_name":"Site","area":"North",
            "location_url":"https://maps.apple.com/?q=North","project_stage":"completed","status":"active"}
    assert api.post(base+"/projects",json=site | {"location_url":"https://other.test/maps"}).status_code == 422
    project = api.post(base+"/projects",json=site).json()["id"]
    for maps in ("https://maps.apple/p/site", "https://maps.app.goo.gl/sample", "https://www.google.co.in/maps/place/Site"):
        result = api.put(base+"/projects/"+project,json=site | {"location_url":maps})
        assert result.status_code == 200 and result.json()["location_url"] == maps
    for kind in ("employee","contractor"):
        person = {"workforce_type":kind,"full_name":kind}
        worker = api.post(base+"/workforce",json=person).json()["id"]
        detail_url = base+f"/{kind}-details"
        profile, = api.get(detail_url,params={"workforce_id":worker}).json()
        assert api.put(detail_url+"/"+profile["id"],json={"notes":"profile"}).status_code == 200
        assert api.put(base+"/workforce/"+worker,json=person | {"status":"inactive"}).status_code == 200
        assert api.get(detail_url+"/"+profile["id"]).json()["status"] == "inactive"
        assert api.delete(detail_url+"/"+profile["id"]).status_code == 405
        assert api.put(base+"/workforce/"+worker,json=person).status_code == 200
        assert api.post(base+"/workforce-aliases",json={"workforce_id":worker,"alias":"Alias"}).status_code == 201
        assert api.post(base+"/assignments",json={"workforce_id":worker,"project_id":project,
                       "role":"Installer","assigned_date":"2026-12-01"}).status_code == 201
        session = {"workforce_id":worker,"project_id":project,"attendance_date":"2026-12-13",
                   "check_in":"2026-12-13T09:00:00+05:30","check_out":"2026-12-13T13:00:00+05:30",
                   "status":"present","break_minutes":20}
        first = api.post(base+"/attendance",json=session)
        assert first.status_code == 201, first.text
        assert first.json()["recorded_by"] == str(owner)
        assert api.post(base+"/attendance",json=session).status_code == 409
        assert api.post(base+"/attendance",json=session | {"break_minutes":241}).status_code == 422
        assert api.post(base+"/attendance",json=session | {"status":"absent"}).status_code == 422
        assert api.post(base+"/attendance",json=session | {"check_in":session["check_out"],
                        "check_out":"2026-12-13T14:00:00+05:30"}).status_code == 201
    app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(base+"/attendance").status_code == 403
    assert api.get(f"/api/v1/businesses/{other}/attendance").json() == []


def test_ledger_rules_questions_and_human_corrections(directories):
    from mg_receipt_api.app.modules.clarifications.worker import reconcile_next
    api, business, other, owner, admin, outsider = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: owner
    client = api.post(base+"/clients",json={"name":"Client"}).json()["id"]
    site = {"client_id":client,"project_code":"SITE","project_name":"Site"}
    project = api.post(base+"/projects",json=site).json()["id"]
    category = {"name":"Material","transaction_type":"money_out","requires_project":True}
    cat = api.post(base+"/categories",json=category).json()["id"]
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO public.transactions_live (business_id,amount,message) VALUES (%s,51,'synthetic')
            RETURNING id""",(business,))
        transaction = cur.fetchone()[0]
        cur.execute("INSERT INTO public.transactions_live (amount) VALUES (10)")
    assert reconcile_next()
    questions = base+"/clarifications"
    question, = api.get(questions).json()
    assert question["field_name"] == "category_id"
    answer_url = questions+"/"+question["id"]+"/resolve"
    assert api.post(answer_url,json={"answer":"Invalid","resolved_value":str(uuid4())}).status_code == 409
    app.dependency_overrides[current_user] = lambda: admin
    assert api.post(answer_url,json={"answer":"Material","resolved_value":cat}).status_code == 200
    assert api.post(answer_url,json={"answer":"Material","resolved_value":cat}).status_code == 200
    assert reconcile_next()
    project_question, = api.get(questions).json()
    assert project_question["field_name"] == "project_id"
    response = api.post(questions+"/"+project_question["id"]+"/resolve",json={"answer":"Site","resolved_value":project})
    assert response.status_code == 200, response.text
    ledger, = api.get(base+"/transactions").json()
    assert (ledger["id"],ledger["client_id"],ledger["message"],ledger["verified_by"]) == (transaction,client,"synthetic",str(admin))
    assert ledger["context_status"] == "complete"
    assert api.get(base+"/transactions?needs_context=true").json() == []
    assert api.put(base+"/categories/"+cat,json=category | {"requires_vendor":True}).status_code == 200
    assert api.get(base+"/transactions?needs_context=true").json()[0]["context_status"] == "partial"
    url = base+f"/transactions/{transaction}"
    assert api.patch(url,json={"transaction_type":"money_in"}).status_code == 409
    assert api.patch(url,json={"amount":2}).status_code == 422
    ask = {"entity_type":"projects","entity_id":project,"field_name":"area","question":"Which locality?",
           "agent_name":"site_agent","suggested_value":"North"}
    pending = api.post(questions,json=ask)
    assert pending.status_code == 201, pending.text
    assert api.post(questions,json=ask).status_code == 409
    assert api.put(base+"/projects/"+project,json=site | {"area":"Manual correction"}).status_code == 200
    assert api.post(questions+"/"+pending.json()["id"]+"/resolve",json={"answer":"North","resolved_value":"North"}).status_code == 409
    app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(base+"/transactions").status_code == 403
    assert api.patch(f"/api/v1/businesses/{other}/transactions/{transaction}",json={"notes":"Other"}).status_code == 404
    assert api.post(f"/api/v1/businesses/{other}/clarifications",json=ask).status_code == 404


def test_events_reminders_and_file_delivery(directories,monkeypatch):
    from unittest.mock import Mock
    from mg_receipt_api.app.modules.files import router as files
    from mg_receipt_api.services import receipt_images
    api, business, other, owner, admin, outsider = directories
    app.dependency_overrides[current_user] = lambda: owner
    base = f"/api/v1/businesses/{business}"
    event = api.post(base+"/events",json={"title":"Survey","event_type":"visit","event_date":"2026-12-13T08:00:00Z"})
    assert event.status_code == 201 and event.json()["created_by"] == str(owner)
    worker = api.post(base+"/workforce",json={"full_name":"Worker","workforce_type":"contractor"}).json()
    assert api.post(base+"/event-participants",json={"event_id":event.json()["id"],"workforce_id":worker["id"],
                    "participation_role":"Installer"}).status_code == 201
    reminder = {"title":"Visit","due_date":"2026-12-13T08:00:00Z","assigned_to":str(admin)}
    assert api.post(base+"/reminders",json=reminder | {"assigned_to":str(outsider)}).status_code == 409
    item = api.post(base+"/reminders",json=reminder).json()
    assert api.put(base+"/reminders/"+item["id"],json=reminder | {"status":"completed"}).json()["completed_at"]
    monkeypatch.setattr(files,"settings",SimpleNamespace(receipt_blob_account="local",business_files_enabled=True,max_upload_bytes=1024))
    container = Mock()
    monkeypatch.setattr(receipt_images,"blob_container",lambda:container)
    doc = api.post(base+"/files/documents",files={"file":("sample.txt",b"example","text/plain")})
    assert doc.status_code == 201, doc.text
    path = base+"/files/documents/"+doc.json()["id"]
    assert api.get(path).content == b"example"
    assert receipt_images.deliver_next_file()
    container.get_blob_client.return_value.upload_blob.assert_called_once_with(b"example",overwrite=True)
    assert api.delete(path).status_code == 204
    assert receipt_images.deliver_next_file()
    container.get_blob_client.return_value.delete_blob.assert_called_once()
    assert api.get(path).status_code == 404


def test_receipt_ownership_archive_and_business_read_boundary(directories,monkeypatch):
    from dataclasses import replace
    from unittest.mock import Mock
    from mg_receipt_api import routes
    from mg_receipt_api.services import receipt_images
    api, business, other, owner, admin, outsider = directories
    settings = replace(routes.settings, api_key="synthetic", transactions_table="public.transactions_live",
                       receipt_business_id=business, receipt_blob_account="local", business_files_enabled=True)
    for module in (routes, receipt_images):
        monkeypatch.setattr(module,"settings",settings)
    monkeypatch.setattr(routes,"call_azure_ocr",lambda image:{"analyzeResult":{}})
    monkeypatch.setattr(routes,"receipt_classifier",lambda data:"synthetic")
    local_time = datetime.now(timezone(timedelta(minutes=330))).replace(tzinfo=None)
    monkeypatch.setattr(routes,"redirect_receipt",lambda *args:SimpleNamespace(parse=lambda:{
        "amount":20, "date_of_transaction":local_time.isoformat(sep=" ", timespec="seconds")
    }))
    upload=Mock()
    monkeypatch.setattr(receipt_images,"upload_image",upload)
    headers={"x-api-key":"synthetic"}
    receipt=api.post("/extract-receipt",content=b"synthetic receipt",headers=headers)
    assert receipt.status_code==200, receipt.text
    assert set(receipt.json()) == {"message", "data", "confidence"}
    upload.assert_not_called()
    app.dependency_overrides[current_user]=lambda:owner
    base=f"/api/v1/businesses/{business}"
    row,=api.get(base+"/transactions").json()
    rid = row["id"]
    assert row["source"]=="apple_shortcuts" and row["context_status"]=="partial"
    assert row["transaction_type"] == "money_out"
    assert "transaction_type" not in receipt.json()["data"]
    dashboard = api.get(base+"/dashboard").json()
    assert dashboard["metrics"]["received"] == 0
    assert dashboard["metrics"]["spent"] == 20
    assert receipt_images.deliver_next_image()
    upload.assert_called_once()
    item,=api.get(base+"/files/transaction_attachments").json()
    assert item["transaction_id"]==rid and item["business_id"]==business
    assert api.delete(base+"/files/transaction_attachments/"+item["id"]).status_code==409
    monkeypatch.setattr(routes, "settings", replace(settings, receipt_business_id=other))
    replay = api.post("/extract-receipt", content=b"synthetic receipt", headers=headers)
    assert replay.status_code == 200, replay.text
    assert set(replay.json()) == {"message", "data", "confidence"}
    assert [entry["id"] for entry in api.get(base + "/transactions").json()] == [rid]
    app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(f"/api/v1/businesses/{other}/transactions").json() == []
    with db.get_connection() as conn,conn.cursor() as cur:
        cur.execute("SET LOCAL ROLE authenticated")
        cur.execute("SELECT set_config('request.jwt.claim.sub',%s,true)",(str(outsider),))
        cur.execute("SELECT count(*) FROM public.transaction_attachments")
        assert cur.fetchone()[0]==0
        cur.execute("SELECT has_table_privilege('authenticated','public.transactions_live','SELECT')")
        assert cur.fetchone()[0] is False


def test_voice_standups_use_one_call_per_slot_and_keep_answers_for_review(directories, monkeypatch):
    import json
    from decimal import Decimal
    from unittest.mock import Mock
    from mg_receipt_api.app.integrations import sarvam_voice
    from mg_receipt_api.app.modules.voice import worker
    from mg_receipt_api.app.modules.voice.settings import VoiceSettings

    api, business, other, owner, admin, outsider = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: owner
    client = api.post(base + "/clients", json={"name": "Test client"}).json()["id"]
    project = api.post(base + "/projects", json={
        "client_id": client, "project_name": "Test site", "project_code": "V01"
    }).json()["id"]
    with db.get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("""
            INSERT INTO public.workforce (business_id,full_name,workforce_type)
            SELECT %s, 'Worker ' || n, 'employee' FROM generate_series(1,7) n
            RETURNING id
        """, (business,))
        workers = [row[0] for row in cursor.fetchall()]
        cursor.execute("""
            INSERT INTO public.workforce(business_id,full_name,workforce_type,status)
            VALUES (%s,'Inactive worker','employee','inactive'),(%s,'Other business worker','employee','active')
        """, (business, other))
        cursor.execute("""
            INSERT INTO public.projects(business_id,client_id,project_name,project_code)
            SELECT %s,%s,'Extra project ' || n,'EX' || n FROM generate_series(1,6) n
        """, (business, client))
        cursor.execute("""
            INSERT INTO public.project_assignments
                (business_id,project_id,workforce_id,role,assigned_date,status)
            VALUES (%s,%s,%s,'installer','2026-12-17','active')
        """, (business, project, workers[0]))
    expense = api.post(base + "/transactions", json={
        "amount": 125, "transaction_type": "money_out", "date_of_transaction": "2026-12-17T12:00:00",
    }).json()["id"]
    assert api.post(base + "/transactions", json={
        "amount": 300, "transaction_type": "money_in", "date_of_transaction": "2026-12-17T13:00:00",
        "client_id": client,
    }).status_code == 201
    question = api.post(base + "/clarifications", json={
        "entity_type": "transactions_live", "entity_id": str(expense), "field_name": "description",
        "question": "What was this expense for?", "agent_name": "ledger_review"
    }).json()
    callback_secret = "a" * 48
    monkeypatch.setenv("VOICE_CALLBACK_SECRET", callback_secret)
    config = VoiceSettings(
        business_id=business, owner_phone="+919999999999", agent_phone="+918888888888",
        org_id="test-org", workspace_id="test-workspace", app_id="test-agent",
        app_version=1, connection_id="test-connection", api_key="synthetic",
        callback_url="https://api.example.test/api/v1/voice/sarvam/callback",
        callback_secret=callback_secret,
    )
    response = Mock(ok=True, status_code=200)
    response.json.return_value = {"attempt_id": "morning-attempt"}
    dial = Mock(return_value=response)
    monkeypatch.setattr(sarvam_voice.requests, "post", dial)
    morning = datetime(2026, 12, 17, 3, 30, tzinfo=timezone.utc)
    assert not worker.run_due_call(config, morning - timedelta(minutes=1))
    assert worker.run_due_call(config, morning)
    assert not worker.run_due_call(config, morning + timedelta(minutes=5))
    assert dial.call_count == 1
    body = dial.call_args.kwargs["json"]
    assert body["app_config"]["agent_variables"]["standup_slot"] == "morning"
    briefing = json.loads(body["app_config"]["agent_variables"]["briefing"])
    assert len(briefing["workforce"]) == 7 and len(briefing["active_projects"]) == 7
    assert briefing["workforce"][0]["assigned_sites"] == ["Test site (V01)"]
    assert set(briefing["agenda"]) == {"worker_site_plans", "owner_day_plan"}
    assert not briefing["new_clients_due"] and "questions" not in briefing
    assert "today_transactions" not in briefing
    callback = {
        "attempt_id": "morning-attempt", "status": "connected", "app_id": "test-agent",
        "app_version": 1, "duration": 45, "interaction_id": "test-interaction",
        "webhook_config": body["webhook_config"],
        "final_agent_variables": {
            "owner_confirmed": "yes", "owner_day_plan": "Visit the test site",
            "worker_site_plans": "Worker 1: Test site",
            "question_1_answer": "Unexpected morning answer"
        },
    }
    bad_callback = dict(callback, attempt_id="unexpected")
    path = "/api/v1/voice/sarvam/callback"
    assert api.post(path, json=bad_callback).status_code == 409
    bad_metadata = dict(body["webhook_config"]["metadata"], callback_token="0" * 64)
    assert api.post(path, json=dict(callback, webhook_config={"metadata": bad_metadata})).status_code == 401
    assert api.post(path, json=callback).status_code == 200
    assert api.post(path, json=callback).status_code == 200
    pending, = api.get(base + "/clarifications").json()
    assert pending["voice_response"] is None
    assert pending["status"] == "pending"
    assert api.get(base + "/projects").json()[0]["area"] is None
    history, = api.get(base + "/voice-calls").json()
    assert "Worker 1: Test site" in history["summary"]
    assert "Visit the test site" in history["summary"]
    assert history["answered_count"] == 0 and history["status"] == "connected"
    assert "questions" not in history and "attempt_id" not in history

    evening = morning + timedelta(hours=12)
    response.json.return_value = {"attempt_id": "evening-attempt"}
    assert worker.run_due_call(config, evening)
    assert not worker.run_due_call(config, evening)
    assert dial.call_count == 2
    body = dial.call_args.kwargs["json"]
    assert body["app_config"]["agent_variables"]["standup_slot"] == "evening"
    briefing = json.loads(body["app_config"]["agent_variables"]["briefing"])
    assert "project_progress" in briefing["agenda"] and "completed_work" in briefing["agenda"]
    assert briefing["new_clients_due"]
    assert briefing["questions"][0]["question"] == "What was this expense for?"
    assert briefing["questions"][0]["transaction_position"] == 1
    assert [Decimal(row["amount"]) for row in briefing["today_transactions"]] == [125, 300]
    assert question["id"] not in json.dumps(briefing)
    assert Decimal(briefing["cash"]["recorded_spent"]) == 125
    assert Decimal(briefing["cash"]["recorded_received"]) == 300
    assert briefing["cash"]["receipts_by_client"][0]["client_name"] == "Test client"
    assert Decimal(briefing["cash"]["receipts_by_client"][0]["amount"]) == 300
    missed = dict(callback, attempt_id="evening-attempt", status="no_answer",
                  webhook_config=body["webhook_config"])
    assert api.post(path, json=missed).status_code == 200
    latest = api.get(base + "/voice-calls").json()
    assert any(row["status"] == "no_answer" and row["summary"] is None for row in latest)

    next_evening = evening + timedelta(days=1)
    response.json.return_value = {"attempt_id": "next-evening"}
    assert worker.run_due_call(config, next_evening)
    body = dial.call_args.kwargs["json"]
    briefing = json.loads(body["app_config"]["agent_variables"]["briefing"])
    assert briefing["new_clients_due"]
    answered = dict(callback, attempt_id="next-evening", webhook_config=body["webhook_config"],
                    final_agent_variables={"owner_confirmed": "yes",
                                           "project_progress": "Test site: work remains",
                                           "completed_work": "Worker 1 finished fitting",
                                           "question_1_answer": "Site supplies",
                                           "new_clients_answer": "None"})
    assert api.post(path, json=answered).status_code == 200
    assert api.post(path, json=answered).status_code == 200
    pending, = api.get(base + "/clarifications").json()
    assert pending["voice_response"] == "Site supplies" and pending["status"] == "pending"
    assert api.post(base + "/clarifications/" + question["id"] + "/resolve",
                    json={"answer": "Site supplies", "resolved_value": "Site supplies"}).status_code == 200
    history = api.get(base + "/voice-calls").json()
    assert any("Worker 1 finished fitting" in (row["summary"] or "") and row["answered_count"] == 1
               for row in history)
    for days, expected in ((1, False), (2, False), (3, True)):
        response.json.return_value = {"attempt_id": f"evening-after-{days}"}
        assert worker.run_due_call(config, next_evening + timedelta(days=days))
        body = dial.call_args.kwargs["json"]
        briefing = json.loads(body["app_config"]["agent_variables"]["briefing"])
        assert briefing["new_clients_due"] is expected
        assert ("new_clients_answer" in briefing["agenda"]) is expected
    assert api.get(f"/api/v1/businesses/{other}/voice-calls").status_code == 403
    app.dependency_overrides[current_user] = lambda: outsider
    assert api.get(base + "/voice-calls").status_code == 403
    assert api.get(f"/api/v1/businesses/{other}/voice-calls").json() == []


def test_evening_briefing_includes_daily_transactions_and_only_missing_context(directories):
    from datetime import date
    from psycopg2.extras import RealDictCursor
    from mg_receipt_api.app.modules.voice.agenda import build_briefing

    api, business, other, owner, _, _ = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: owner
    client = api.post(base + "/clients", json={"name": "Client Alpha"}).json()["id"]
    project = api.post(base + "/projects", json={
        "client_id": client, "project_name": "Project Alpha", "project_code": "A01", "area": "Test area",
    }).json()["id"]
    category = api.post(base + "/categories", json={
        "name": "Materials", "transaction_type": "money_out", "requires_project": True,
        "requires_client": True,
    }).json()["id"]
    with db.get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            INSERT INTO public.transactions_live
                (business_id, date_of_transaction, amount, transaction_type, category_id, project_id,
                 receiver_name, message, description, utr, sent_from)
            VALUES (%s,'2026-12-17 00:00:00',1250.75,'money_out',%s,%s,
                    'Supplier','Glass fitting','Glass panels','private-utr','private-account')
            RETURNING id
        """, (business, category, project))
        complete = cursor.fetchone()["id"]
        cursor.execute("""
            INSERT INTO public.transactions_live
                (business_id, date_of_transaction, amount, transaction_type, category_id, receiver_name)
            VALUES (%s,'2026-12-17 20:58:00',383.21,'money_out',%s,'Supplier') RETURNING id
        """, (business, category))
        incomplete = cursor.fetchone()["id"]
        cursor.execute("""
            INSERT INTO public.transactions_live (business_id,date_of_transaction,amount,transaction_type,message)
            VALUES (%s,'2026-12-16 23:59:59',999,'money_out','Previous day'),
                   (%s,'2026-12-18 00:00:00',999,'money_out','Next day'),
                   (%s,'2026-12-17 12:00:00',999,'money_out','Other business'),
                   (%s,'2026-12-17 20:59:00',NULL,NULL,NULL)
        """, (business, business, other, business))
    for target, field in ((complete, "project_id"), (incomplete, "project_id"), (incomplete, "description")):
        response = api.post(base + "/clarifications", json={
            "entity_type": "transactions_live", "entity_id": str(target), "field_name": field,
            "question": f"Missing {field}?", "agent_name": "ledger_review",
        })
        assert response.status_code == 201, response.text
    with db.get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        briefing, questions = build_briefing(cursor, business, date(2026, 12, 17), "evening")
    full, partial, unknown = briefing["today_transactions"]
    assert full["amount"] == "1250.75" and partial["amount"] == "383.21"
    assert full["project_name"] == "Project Alpha" and full["client_name"] == "Client Alpha"
    assert full["category_name"] == "Materials" and full["message"] == "Glass fitting"
    assert full["missing_fields"] == []
    assert partial["missing_fields"] == ["project_id", "description"]
    assert unknown["amount"] is None and unknown["transaction_type"] is None
    assert set(unknown["missing_fields"]) == {"amount", "transaction_type", "category_id", "description"}
    assert str(briefing["cash"]["recorded_spent"]) == "1633.96"
    assert briefing["cash"]["unknown_amount_count"] == 1
    assert len(questions) == 2
    assert {question["field_name"] for question in questions} == {"project_id", "description"}
    assert all(question["transaction_position"] == partial["position"] for question in questions)
    assert all("transaction_id" not in row and "client_id" not in row for row in briefing["today_transactions"])
    assert "private-utr" not in str(briefing) and "private-account" not in str(briefing)
    assert "Other business" not in str(briefing)
    with db.get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cursor:
        cursor.execute("""
            UPDATE public.ai_clarifications SET context=jsonb_build_object('voice_response','Project Alpha')
            WHERE business_id=%s AND entity_id=%s AND field_name='project_id'
        """, (business, str(incomplete)))
        briefing, questions = build_briefing(cursor, business, date(2026, 12, 17), "evening")
        assert briefing["today_transactions"][1]["answered_fields"] == ["project_id"]
        assert [question["field_name"] for question in questions] == ["description"]
        empty, _ = build_briefing(cursor, business, date(2026, 12, 19), "evening")
        assert empty["today_transactions"] == [] and empty["cash"]["recorded_spent"] == 0


def test_voice_confirmed_structured_answers_write_to_business_tables(directories, monkeypatch):
    import json
    from decimal import Decimal
    from unittest.mock import Mock
    from mg_receipt_api.app.integrations import sarvam_voice
    from mg_receipt_api.app.modules.voice import worker
    from mg_receipt_api.app.modules.voice.settings import VoiceSettings

    api, business, other, owner, _, outsider = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: owner

    def create(path, payload):
        response = api.post(base + path, json=payload)
        assert response.status_code == 201, response.text
        return response.json()

    client = create('/clients', {'name': 'Client One'})
    project = create('/projects', {'client_id': client['id'], 'project_name': 'Site One', 'project_code': 'ONE',
                                   'area': 'North Park'})
    workers = [create('/workforce', {'full_name': name, 'workforce_type': 'employee'})
               for name in ('Worker One', 'Worker Two', 'Worker Three')]
    sunil = create('/workforce', {'full_name': 'Sunil', 'workforce_type': 'employee', 'specialization': 'Carpentry'})
    create('/workforce', {'full_name': 'Sunil', 'workforce_type': 'employee', 'specialization': 'Glass'})
    create('/workforce-aliases', {'workforce_id': workers[0]['id'], 'alias': 'W1', 'is_verified': True})
    category = create('/categories', {'name': 'Materials', 'transaction_type': 'money_out',
                                      'requires_project': True, 'requires_client': True})
    expense = create('/transactions', {'amount': '1250.75', 'transaction_type': 'money_out',
                                       'date_of_transaction': '2026-12-17T12:00:00'})
    stale = create('/transactions', {'amount': '83.25', 'transaction_type': 'money_out',
                                     'date_of_transaction': '2026-12-17T14:00:00'})
    conflicting = create('/transactions', {'amount': '22.00', 'transaction_type': 'money_out',
                                           'date_of_transaction': '2026-12-17T15:00:00'})
    question = create('/clarifications', {'entity_type': 'transactions_live', 'entity_id': str(expense['id']),
        'field_name': 'description', 'question': 'What was this for?', 'agent_name': 'ledger_review'})
    app.dependency_overrides[current_user] = lambda: outsider
    foreign = api.post(f'/api/v1/businesses/{other}/workforce', json={
        'full_name': 'Worker One', 'workforce_type': 'employee',
    }).json()
    app.dependency_overrides[current_user] = lambda: owner

    secret = 'a' * 48
    monkeypatch.setenv('VOICE_CALLBACK_SECRET', secret)
    config = VoiceSettings(business_id=business, owner_phone='+919999999999', agent_phone='+918888888888',
        org_id='test', workspace_id='test', app_id='test-agent', app_version=5, connection_id='test',
        api_key='synthetic', callback_secret=secret, callback_url='https://example.test/api/v1/voice/sarvam/callback')
    response = Mock(ok=True, status_code=200)
    dial = Mock(return_value=response)
    monkeypatch.setattr(sarvam_voice.requests, 'post', dial)
    morning = datetime(2026, 12, 17, 3, 30, tzinfo=timezone.utc)
    callback_path = '/api/v1/voice/sarvam/callback'

    def dispatch_and_payload(when, attempt):
        response.json.return_value = {'attempt_id': attempt}
        assert worker.run_due_call(config, when)
        body = dial.call_args.kwargs['json']
        return json.loads(body['app_config']['agent_variables']['briefing']), {
            'attempt_id': attempt, 'status': 'connected', 'app_id': 'test-agent', 'app_version': 5,
            'duration': 45, 'webhook_config': body['webhook_config'],
        }

    _, morning_call = dispatch_and_payload(morning, 'structured-morning')
    morning_actions = [
        {'kind': 'event', 'event_type': 'planned_site_visit', 'confirmed': True, 'title': 'Bricks at Site One',
         'project': 'North Park', 'workers': ['W1'], 'time': '11:00'},
        {'kind': 'event', 'event_type': 'planned_work', 'confirmed': True, 'title': 'Joinery team',
         'project': 'Client One', 'workers': ['Worker Two', 'Worker Three', 'Sunil | Carpentry | employee']},
        {'kind': 'event', 'event_type': 'meeting', 'confirmed': True, 'owner_activity': True,
         'title': 'Owner meeting', 'location': 'Andhra'},
        {'kind': 'event', 'event_type': 'planned_work', 'confirmed': True, 'title': 'Unresolved worker task',
         'project': 'ONE', 'workers': ['W1', 'Unknown worker']},
        {'kind': 'assignment', 'confirmed': True, 'project': 'ONE', 'worker': 'W1', 'role': 'Installer'},
        {'kind': 'event', 'confirmed': False, 'event_type': 'meeting', 'title': 'Unconfirmed appointment'},
    ]
    morning_call['final_agent_variables'] = {'owner_confirmed': 'yes', 'worker_site_plans': 'Confirmed worker plans',
                                             'unresolved_details': 'Which unknown worker was intended?',
                                             'structured_updates': json.dumps(morning_actions)}
    for _ in range(2):
        result = api.post(callback_path, json=morning_call)
        assert result.status_code == 200, result.text
    events = {entry['title']: entry for entry in api.get(base + '/events').json()}
    assert len(events) == 4 and 'Unconfirmed appointment' not in events
    assert events['Bricks at Site One']['project_id'] == project['id']
    assert events['Bricks at Site One']['client_id'] == client['id']
    assert datetime.fromisoformat(events['Bricks at Site One']['event_date']).astimezone(timezone.utc) == datetime(2026,12,17,5,30,tzinfo=timezone.utc)
    assert events['Bricks at Site One']['participants'] == [{
        'workforce_id': workers[0]['id'], 'full_name': 'Worker One', 'participation_role': 'planned_worker'}]
    assert {p['workforce_id'] for p in events['Joinery team']['participants']} == {workers[1]['id'], workers[2]['id'], sunil['id']}
    assert events['Joinery team']['project_id'] == project['id']
    assert 'Andhra' in events['Owner meeting']['description'] and not events['Owner meeting']['participants']
    assert events['Unresolved worker task']['participants'][0]['workforce_id'] == workers[0]['id']
    assert 'Unknown worker' in events['Unresolved worker task']['description']
    assert foreign['id'] not in json.dumps(events)
    assert len(api.get(base + '/assignments').json()) == 1
    assert not api.get(base + '/attendance').json()
    morning_history, = api.get(base + '/voice-calls').json()
    assert any(a['status'] == 'applied_with_review' for a in morning_history['structured_results'])
    assert 'Needs review' in morning_history['summary']
    assert 'Which unknown worker was intended?' in morning_history['summary']

    # The evening callback must use the persisted call-local positions even after a late receipt arrives.
    briefing, evening_call = dispatch_and_payload(morning + timedelta(hours=12), 'structured-evening')
    assert briefing['questions'][0]['transaction_position'] == 1
    assert briefing['today_transactions'][0]['amount'] == '1250.75'
    late = create('/transactions', {'amount': '9', 'transaction_type': 'money_out',
                                    'date_of_transaction': '2026-12-17T08:00:00'})
    assert api.patch(base + f"/transactions/{stale['id']}", json={'description': 'Human edit'}).status_code == 200
    evening_actions = [
        {'kind': 'transaction_context', 'confirmed': True, 'question_position': 1, 'changes': {'description': 'Glass panels'}},
        {'kind': 'transaction_context', 'confirmed': True,
         'payment_reference': {'amount': '1250.75', 'day': '2026-12-17', 'time': '12:00'},
         'changes': {'category': 'Materials', 'project': 'ONE'}},
        {'kind': 'transaction_context', 'confirmed': True, 'transaction_position': 1, 'changes': {'amount': '1.00'}},
        {'kind': 'transaction_context', 'confirmed': True, 'transaction_position': 2, 'changes': {'project': 'ONE'}},
        {'kind': 'transaction_context', 'confirmed': True, 'transaction_position': 3, 'changes': {'description': 'First answer'}},
        {'kind': 'transaction_context', 'confirmed': True, 'transaction_position': 3, 'changes': {'description': 'Contradictory answer'}},
        {'kind': 'transaction_context', 'confirmed': True, 'payment_reference': {'amount': '22.00'},
         'changes': {'notes': 'Amount alone is insufficient'}},
        {'kind': 'project_progress', 'confirmed': True, 'project': 'ONE', 'stage': 'in_progress',
         'progress': 'Panel fitting completed', 'remaining_work': 'Paint'},
        {'kind': 'milestone', 'confirmed': True, 'project': 'ONE', 'title': 'Painting', 'is_new': True,
         'status': 'pending', 'due_date': '2026-12-20'},
        {'kind': 'event', 'confirmed': True, 'event_type': 'completed_work', 'title': 'Panels fitted',
         'project': 'ONE', 'workers': ['W1']},
        {'kind': 'attendance', 'confirmed': True, 'worker': 'W1', 'project': 'ONE', 'status': 'present',
         'check_in': '09:00', 'check_out': '17:00'},
        {'kind': 'new_project', 'confirmed': True, 'is_new': True, 'name': 'New Site', 'code': 'NEW', 'client': 'New Client'},
        {'kind': 'new_client', 'confirmed': True, 'newly_onboarded': True, 'name': 'New Client', 'city': 'Hyderabad'},
        {'kind': 'new_transaction', 'confirmed': True, 'unrecorded': True, 'transaction_type': 'money_in',
         'amount': '500.25', 'project': 'NEW', 'description': 'Client advance', 'payment_method': 'cash'},
        {'kind': 'new_transaction', 'confirmed': True, 'unrecorded': True, 'amount': '1250.75', 'transaction_type': 'money_out'},
        {'kind': 'reminder', 'confirmed': True, 'title': 'Call client', 'client': 'New Client', 'due_date': '2026-12-18'},
        {'kind': 'attendance', 'confirmed': True, 'worker': 'Worker Two', 'project': 'ONE', 'status': 'present', 'day': '2026-12-18'},
        {'kind': 'unknown_table', 'confirmed': True},
    ]
    evening_call['final_agent_variables'] = {'owner_confirmed': 'yes', 'question_1_answer': 'Glass panels',
        'new_clients_answer': 'New Client', 'structured_updates': json.dumps(evening_actions)}
    for _ in range(2):
        result = api.post(callback_path, json=evening_call)
        assert result.status_code == 200, result.text
    ledger = {row['id']: row for row in api.get(base + '/transactions').json()}
    assert len(ledger) == 5  # Three original receipts, one late receipt and one new client payment.
    assert Decimal(str(ledger[expense['id']]['amount'])) == Decimal('1250.75')
    assert ledger[expense['id']]['description'] == 'Glass panels'
    assert ledger[expense['id']]['project_id'] == project['id'] and ledger[expense['id']]['category_id'] == category['id']
    assert ledger[expense['id']]['client_id'] == client['id'] and ledger[expense['id']]['context_status'] == 'complete'
    assert ledger[late['id']]['project_id'] is None and ledger[stale['id']]['description'] == 'Human edit'
    assert ledger[stale['id']]['project_id'] is None
    assert ledger[conflicting['id']]['description'] is None and ledger[conflicting['id']]['notes'] is None
    history_questions = api.get(base + '/clarifications?status=resolved').json()
    assert any(q['id'] == question['id'] and q['resolution_source'] == 'voice_agent' and q['resolved_by'] is None
               and q['resolved_value'] == 'Glass panels' for q in history_questions)
    updated = api.get(base + '/projects/' + project['id']).json()
    assert updated['project_stage'] == 'in_progress' and 'Paint' in updated['notes']
    assert len(api.get(base + '/project-milestones').json()) == 1
    assert len(api.get(base + '/attendance').json()) == 1
    new_projects = [p for p in api.get(base + '/projects').json() if p['project_code'] == 'NEW']
    assert len(new_projects) == 1
    received = next(row for row in ledger.values() if row['source'] == 'voice_agent')
    assert Decimal(str(received['amount'])) == Decimal('500.25') and received['project_id'] == new_projects[0]['id']
    assert len(api.get(base + '/reminders').json()) == 1
    with db.get_connection() as conn, conn.cursor() as cursor:
        cursor.execute("""SELECT count(*) FROM public.audit_logs WHERE business_id=%s AND change_source='voice_agent'
            AND metadata ? 'voice_call_id'""", (business,))
        assert cursor.fetchone()[0] > 10
    evening_history = next(c for c in api.get(base + '/voice-calls').json() if c['slot'] == 'evening')
    assert evening_history['answered_count'] == 1
    reasons = [r.get('reason', '') for r in evening_history['structured_results'] if r['status'] == 'review']
    assert any('changed after' in reason for reason in reasons)
    assert any('conflicts with' in reason for reason in reasons)
    assert any('may already be recorded' in reason for reason in reasons)
    assert any('Conflicting confirmed details' in reason for reason in reasons)

    _, unconfirmed_call = dispatch_and_payload(morning + timedelta(days=1), 'unconfirmed-morning')
    unconfirmed_call['final_agent_variables'] = {'owner_confirmed': 'no', 'structured_updates': json.dumps([
        {'kind': 'event', 'event_type': 'meeting', 'confirmed': True, 'title': 'Unverified identity meeting'},
    ])}
    assert api.post(callback_path, json=unconfirmed_call).status_code == 200
    assert not any(e['title'] == 'Unverified identity meeting' for e in api.get(base + '/events').json())

    _, malformed_call = dispatch_and_payload(morning + timedelta(days=1, hours=12), 'malformed-evening')
    malformed_call['final_agent_variables'] = {'owner_confirmed': 'yes', 'structured_updates': 'not an array',
                                                'completed_work': 'Unstructured progress retained for review'}
    assert api.post(callback_path, json=malformed_call).status_code == 200
    latest = api.get(base + '/voice-calls').json()[0]
    assert 'Unstructured progress retained' in latest['summary'] and 'Needs review' in latest['summary']


def test_voice_unknown_submission_is_not_redialed(directories, monkeypatch):
    from unittest.mock import Mock
    from requests import Timeout
    from mg_receipt_api.app.modules.voice import worker
    from mg_receipt_api.app.modules.voice.settings import VoiceSettings

    api, business, _, owner, _, _ = directories
    app.dependency_overrides[current_user] = lambda: owner
    config = VoiceSettings(
        business_id=business, owner_phone="+919999999999", agent_phone="+918888888888",
        org_id="test", workspace_id="test", app_id="test", app_version=1,
        connection_id="test", api_key="synthetic", callback_secret="a" * 48,
        callback_url="https://api.example.test/api/v1/voice/sarvam/callback"
    )
    dial = Mock(side_effect=Timeout)
    monkeypatch.setattr(worker, "place_call", dial)
    morning = datetime(2026, 12, 17, 3, 30, tzinfo=timezone.utc)
    assert worker.run_due_call(config, morning)
    assert not worker.run_due_call(config, morning + timedelta(minutes=10))
    assert dial.call_count == 1
    call, = api.get(f"/api/v1/businesses/{business}/voice-calls").json()
    assert call["status"] == "unknown"


def test_voice_project_lookup_is_business_scoped_and_disambiguates_sites(directories, monkeypatch):
    api, business, other, owner, _, outsider = directories
    base = f"/api/v1/businesses/{business}"
    app.dependency_overrides[current_user] = lambda: owner
    client = api.post(base + "/clients", json={
        "name": "Test client Alpha", "phone": "9999999999", "city": "Test city",
    }).json()["id"]
    second_client = api.post(base + "/clients", json={"name": "Test client Beta"}).json()["id"]
    project = api.post(base + "/projects", json={
        "client_id": client, "project_name": "Apartment Alpha", "project_code": "ALPHA-01",
        "area": "North Park", "project_type": "Glass fitting", "project_stage": "in_progress",
        "description": "Install glass at the site",
    }).json()["id"]
    second = api.post(base + "/projects", json={
        "client_id": second_client, "project_name": "Apartment Beta", "project_code": "BETA-01",
        "area": "North Park",
    })
    assert second.status_code == 201
    assert api.post(base + "/projects", json={
        "client_id": client, "project_name": "Archived project", "project_code": "OLD-01",
        "area": "North Park", "status": "inactive",
    }).status_code == 201
    assert api.post(base + "/project-aliases", json={
        "project_id": project, "alias": "Glass Tower", "is_verified": True,
    }).status_code == 201
    assert api.post(base + "/project-aliases", json={
        "project_id": project, "alias": "Unverified Landmark",
    }).status_code == 201
    for specialization in ("Glass", "Carpentry"):
        response = api.post(base + "/workforce", json={"full_name": "Sunil", "workforce_type": "employee",
            "specialization": specialization, "phone": "9999999999"})
        assert response.status_code == 201, response.text
        if specialization == "Carpentry":
            assert api.post(base + "/workforce-aliases", json={"workforce_id": response.json()["id"],
                "alias": "Wood specialist", "is_verified": True}).status_code == 201
    assert api.post(base + "/workforce", json={"full_name": "Sunil", "workforce_type": "employee",
        "specialization": "Archived", "status": "inactive"}).status_code == 201
    assert api.post(base + "/vendors", json={"name": "Alpha supplies", "vendor_type": "Materials"}).status_code == 201
    app.dependency_overrides[current_user] = lambda: outsider
    foreign_base = f"/api/v1/businesses/{other}"
    assert api.post(foreign_base + "/workforce", json={"full_name": "Sunil", "workforce_type": "employee",
        "specialization": "Foreign"}).status_code == 201
    foreign_client = api.post(foreign_base + "/clients", json={"name": "Foreign client"}).json()["id"]
    assert api.post(foreign_base + "/projects", json={
        "client_id": foreign_client, "project_name": "Foreign project",
        "project_code": "FOREIGN-01", "area": "North Park",
    }).status_code == 201

    monkeypatch.setenv("VOICE_BUSINESS_ID", business)
    monkeypatch.delenv("VOICE_PROJECT_LOOKUP_KEY", raising=False)
    path = "/api/v1/voice/tools/project-lookup"
    assert api.post(path, json={"site": "North Park"}).status_code == 503
    key = "synthetic-lookup-key-" + "x" * 32
    monkeypatch.setenv("VOICE_PROJECT_LOOKUP_KEY", key)
    headers = {"X-Voice-Lookup-Key": key}
    assert api.post(path, json={"site": "North Park"}).status_code == 401
    assert api.post(path, json={"site": "North Park"}, headers={"X-Voice-Lookup-Key": "wrong"}).status_code == 401
    assert api.post(path, headers=headers, json={"site": "North Park", "business_id": other}).status_code == 422
    response = api.post(path, headers=headers, json={"site": " north park "})
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["status"] == "ambiguous"
    assert {row["client_name"] for row in result["matches"]} == {"Test client Alpha", "Test client Beta"}
    assert not result["more_matches"]
    for site in ("glass tower", "ALPHA-01", "Test client Alpha"):
        found = api.post(path, headers=headers, json={"site": site}).json()
        assert found["status"] == "matched"
        match, = found["matches"]
        assert match["client_name"] == "Test client Alpha"
        assert match["project_type"] == "Glass fitting"
        assert match["project_stage"] == "in_progress"
        assert match["client_city"] == "Test city"
        assert "phone" not in match and "client_id" not in match
    for site in ("Unverified Landmark", "FOREIGN-01", "%%", "Unknown locality"):
        missing = api.post(path, headers=headers, json={"site": site}).json()
        assert missing["status"] == "not_found" and missing["matches"] == []
    workers = api.post(path, headers=headers, json={"site": "workforce: Sunil"}).json()
    assert workers["status"] == "ambiguous"
    assert {row["specialization"] for row in workers["matches"]} == {"Glass", "Carpentry"}
    assert all("id" not in row and "phone" not in row for row in workers["matches"])
    for term in ("Wood specialist", "Sunil | Carpentry | employee"):
        result = api.post(path, headers=headers, json={"site": f"workforce: {term}"}).json()
        assert result["status"] == "matched"
        assert result["matches"][0]["specialization"] == "Carpentry"
    assert api.post(path, headers=headers, json={"site": "client: Test client"}).json()["status"] == "ambiguous"
    assert api.post(path, headers=headers, json={"site": "vendor: Alpha"}).json()["status"] == "matched"



def test_manual_standup_uses_daily_slot_and_business_membership(directories, monkeypatch):
    from unittest.mock import Mock
    from mg_receipt_api.app.modules.voice import worker
    from mg_receipt_api.app.modules.voice.settings import VoiceSettings

    api, business, other, owner, admin, outsider = directories
    path = f"/api/v1/businesses/{business}/voice-calls/trigger"
    config = VoiceSettings(
        business_id=business, owner_phone="+919999999999", agent_phone="+918888888888",
        org_id="test-org", workspace_id="test-workspace", app_id="test-agent",
        app_version=1, connection_id="test-connection", api_key="synthetic",
        callback_url="https://api.example.test/api/v1/voice/sarvam/callback", callback_secret="a" * 48,
    )
    monkeypatch.setattr(VoiceSettings, "from_environment", lambda: config)
    dial = Mock(side_effect=["manual-morning", "manual-evening"])
    monkeypatch.setattr(worker, "place_call", dial)
    app.dependency_overrides[current_user] = lambda: outsider
    assert api.post(path, json={"slot": "morning"}).status_code == 403
    app.dependency_overrides[current_user] = lambda: owner
    monkeypatch.setenv("VOICE_STANDUP_ENABLED", "false")
    assert api.post(path, json={"slot": "morning"}).status_code == 503
    monkeypatch.setenv("VOICE_STANDUP_ENABLED", "true")
    morning = api.post(path, json={"slot": "morning"})
    assert morning.status_code == 202, morning.text
    assert morning.json()["status"] == "submitted"
    assert api.post(path, json={"slot": "morning"}).status_code == 409
    app.dependency_overrides[current_user] = lambda: admin
    assert api.post(path, json={"slot": "evening"}).status_code == 202
    assert api.post(path, json={"slot": "invalid"}).status_code == 422
    assert dial.call_count == 2
    assert {row["slot"] for row in api.get(path.removesuffix("/trigger")).json()} == {"morning", "evening"}
    assert not worker.run_due_call(config, datetime.combine(datetime.now(worker.INDIA).date(), config.morning_time, worker.INDIA))
    assert dial.call_count == 2
