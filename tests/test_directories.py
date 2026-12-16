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
        setup_cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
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
    monkeypatch.setattr(routes,"redirect_receipt",lambda *args:SimpleNamespace(parse=lambda:{"amount":20}))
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
    assert row["source"]=="apple_shortcuts" and row["context_status"]=="pending"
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
