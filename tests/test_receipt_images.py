"""Use RECEIPT_TEST_ADMIN_DSN for integration tests on disposable PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timedelta
import os
from pathlib import Path
import time
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg2
from psycopg2 import sql
import pytest

from azure_app import app
from mg_receipt_api import db, routes
from mg_receipt_api.services import receipt_images as images


@pytest.fixture(scope="module")
def database():
    admin_dsn = os.getenv("RECEIPT_TEST_ADMIN_DSN")
    if not admin_dsn:
        pytest.skip("Set RECEIPT_TEST_ADMIN_DSN to run database integration tests")
    params = psycopg2.extensions.parse_dsn(admin_dsn)
    assert params.get("host") in ("127.0.0.1", "::1")
    name = "receipt_test_" + uuid4().hex
    with closing(psycopg2.connect(admin_dsn)) as admin, admin.cursor() as cur:
        admin.autocommit = True
        cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        try:
            dsn = psycopg2.extensions.make_dsn(admin_dsn, dbname=name)
            with closing(psycopg2.connect(dsn)) as setup, setup, setup.cursor() as c:
                c.execute("""CREATE TABLE public.transactions_dev (
                    id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                    date_of_transaction timestamp, receiver_name text, receiver_bank text,
                    message text, transaction_number text, sent_from text, utr text,
                    receiver_phone_number text, amount numeric, upi_method text,
                    confidence numeric, created_at timestamp)""")
                c.execute("SET LOCAL mg.receipt_ledger = 'public.transactions_dev'")
                path = Path(__file__).resolve().parents[1] / "supabase/migrations"
                c.execute(next(path.glob("*_receipt_image_uploads.sql")).read_text(encoding="utf-8"))
            yield dsn
        finally:
            cur.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


@pytest.fixture
def api(database, monkeypatch):
    settings = replace(
        routes.settings, api_key="synthetic", database_url=database,
        transactions_table="public.transactions_dev", receipt_blob_account="test",
    )
    for module in (db, routes, images):
        monkeypatch.setattr(module, "settings", settings)
    # Only the disposable loopback cluster uses its local TLS configuration.
    monkeypatch.setattr(db, "psycopg2", SimpleNamespace(connect=lambda dsn, **kw: psycopg2.connect(dsn)))
    monkeypatch.setattr(routes, "call_azure_ocr", lambda image: {"analyzeResult": {}})
    monkeypatch.setattr(routes, "receipt_classifier", lambda result: "synthetic")
    parser = SimpleNamespace(parse=lambda: {"amount": 10, "confidence": 1})
    monkeypatch.setattr(routes, "redirect_receipt", lambda *args: parser)
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute("TRUNCATE public.transactions_dev CASCADE")
    return TestClient(app, headers={"x-api-key": "synthetic"})


def assert_legacy_success(response):
    assert response.status_code == 200, response.text
    payload = response.json()
    created_at = datetime.fromisoformat(payload["data"]["created_at"])
    assert created_at.utcoffset() == timedelta(0)
    assert payload == {
        "message": "Receipt data extracted and stored successfully",
        "data": {
            "date_of_transaction": None,
            "status": None,
            "receiver_name": None,
            "receiver_bank": None,
            "message": None,
            "transaction_number": None,
            "sent_from": None,
            "utr": None,
            "receiver_phone_number": None,
            "amount": 10.0,
            "upi_method": None,
            "confidence": 1,
            "created_at": payload["data"]["created_at"],
        },
        "confidence": 1,
    }


def test_upload_failure_retry_and_replay(api, monkeypatch):
    original = b"original multipart image"
    response = api.post("/extract-receipt", files={"file": ("test.png", original, "image/png")})
    assert_legacy_success(response)
    delivery = Mock(side_effect=OSError("simulated outage"))
    monkeypatch.setattr(images, "upload_image", delivery)
    assert images.deliver_next_image()
    assert not images.deliver_next_image()
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute('SELECT transaction_id, image, attempts FROM receipt_uploads."public.transactions_dev"')
        saved_id, image, attempts = cur.fetchone()
        assert bytes(image) == original and attempts == 1
        cur.execute('UPDATE receipt_uploads."public.transactions_dev" SET retry_at = now()')
    delivery.side_effect = None
    assert images.deliver_next_image()
    transaction_id, _, content_type, sent = delivery.call_args.args
    assert (transaction_id, content_type, sent) == (saved_id, "image/png", original)
    assert_legacy_success(api.post("/extract-receipt", content=original))
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute('SELECT image, uploaded_at FROM receipt_uploads."public.transactions_dev"')
        cleared, timestamp = cur.fetchone()
        assert cleared is None and timestamp is not None
        cur.execute("SELECT count(*) FROM public.transactions_dev")
        assert cur.fetchone() == (1,)


def test_concurrent_identical_submissions(api):
    def submit(_):
        return api.post("/extract-receipt", content=b"same")

    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(submit, range(2))
    assert_legacy_success(first)
    assert_legacy_success(second)
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM public.transactions_dev")
        assert cur.fetchone() == (1,)


def test_commit_failure_leaves_no_deliverable_image(api, monkeypatch):
    enqueue = routes.enqueue_image

    def fail_at_commit(cur, *args):
        enqueue(cur, *args)
        cur.execute("""CREATE TABLE public.broken (
            id int REFERENCES public.transactions_dev(id) DEFERRABLE INITIALLY DEFERRED)""")
        cur.execute("INSERT INTO public.broken VALUES (-1)")
        assert not images.deliver_next_image()

    upload = Mock()
    monkeypatch.setattr(images, "upload_image", upload)
    monkeypatch.setattr(routes, "enqueue_image", fail_at_commit)
    assert api.post("/extract-receipt", content=b"rolled back").status_code == 500
    assert not images.deliver_next_image()
    upload.assert_not_called()
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass('public.broken')")
        assert cur.fetchone() == (None,)
        cur.execute("SELECT count(*) FROM public.transactions_dev")
        assert cur.fetchone() == (0,)


@pytest.mark.parametrize("archive", [False, True])
@pytest.mark.parametrize("upload", [
    {"files": {"image": ("test.png", b"receipt", "image/png")}},
    {"files": {"file": ("test.png", b"receipt", "image/png")}},
    {"content": b"receipt", "headers": {"Content-Type": "application/octet-stream"}},
    {"content": b"receipt", "headers": {"Content-Type": "image/png"}},
])
def test_legacy_upload_and_response_contract(api, monkeypatch, archive, upload):
    account = "test" if archive else None
    monkeypatch.setattr(routes, "settings", replace(routes.settings, receipt_blob_account=account))
    ocr = Mock(return_value={"analyzeResult": {}})
    monkeypatch.setattr(routes, "call_azure_ocr", ocr)
    assert_legacy_success(api.post("/extract-receipt", **upload))
    ocr.assert_called_once_with(b"receipt")
    with db.get_connection() as conn, conn.cursor() as cur:
        cur.execute('SELECT count(*) FROM receipt_uploads."public.transactions_dev"')
        assert cur.fetchone() == (int(archive),)


@pytest.mark.parametrize(("headers", "upload", "status_code", "detail"), [
    ({}, {"content": b"receipt"}, 401, "API key missing"),
    ({"x-api-key": "wrong"}, {"content": b"receipt"}, 403, "Invalid API key"),
    ({"x-api-key": "synthetic"}, {"content": b""}, 400, "No image uploaded"),
    ({"x-api-key": "synthetic"}, {"files": {"other": ("test.png", b"receipt")}}, 400,
     "Multipart upload must include a file field named 'image' (or 'file')"),
    ({"x-api-key": "synthetic"}, {"content": b"more than 7 bytes"}, 413, "Image upload is too large"),
])
def test_legacy_request_error_contract(monkeypatch, headers, upload, status_code, detail):
    monkeypatch.setattr(routes, "settings", replace(routes.settings, api_key="synthetic", max_upload_bytes=7))
    ocr = Mock()
    monkeypatch.setattr(routes, "call_azure_ocr", ocr)
    response = TestClient(app).post("/extract-receipt", headers=headers, **upload)
    assert response.status_code == status_code
    assert response.json() == {"detail": detail}
    ocr.assert_not_called()


def test_worker_recovers_committed_image_at_startup(api, monkeypatch):
    upload = Mock()
    monkeypatch.setattr(images, "upload_image", upload)
    original = b"pending at startup"
    assert_legacy_success(api.post("/extract-receipt", content=original))
    with api:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            with db.get_connection() as conn, conn.cursor() as cur:
                cur.execute('SELECT uploaded_at FROM receipt_uploads."public.transactions_dev"')
                if cur.fetchone()[0] is not None:
                    break
            time.sleep(0.1)
        else:
            pytest.fail("worker did not acknowledge upload")
    upload.assert_called_once()
    assert upload.call_args.args[-1] == original


def test_create_only_blob_retry_checks_existing_object(monkeypatch):
    exceptions = pytest.importorskip("azure.core.exceptions")
    pytest.importorskip("azure.storage.blob")
    container = Mock()
    monkeypatch.setattr(images, "blob_container", lambda: container)
    monkeypatch.setattr(images, "ledger_parts", lambda: ("public", "transactions_dev"))
    blob = container.get_blob_client.return_value
    blob.upload_blob.side_effect = exceptions.ResourceExistsError("lost acknowledgement")
    blob.get_blob_properties.return_value = SimpleNamespace(size=3, metadata={"sha256": "digest"})
    images.upload_image(42, "digest", "image/png", b"png")
    container.get_blob_client.assert_called_once_with("public/transactions_dev/42/digest")
    assert blob.upload_blob.call_args.kwargs["overwrite"] is False
    blob.get_blob_properties.return_value.metadata = {}
    with pytest.raises(exceptions.ResourceExistsError):
        images.upload_image(42, "digest", "image/png", b"png")
