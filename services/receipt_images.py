import asyncio
from contextlib import asynccontextmanager
from functools import lru_cache
import logging
import re

from psycopg2 import sql

from ..config import settings
from ..db import get_connection


logger = logging.getLogger(__name__)


def ledger_parts():
    parts = settings.require_transactions_table()
    return ("public", parts[0]) if len(parts) == 1 else parts


def upload_table():
    return sql.Identifier("receipt_uploads", ".".join(ledger_parts()))


def existing_upload(cur, digest):
    # Serialize concurrent submissions of the same bytes across API workers.
    lock_id = int.from_bytes(bytes.fromhex(digest)[:8], "big", signed=True)
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (lock_id,))
    cur.execute(sql.SQL("""
        SELECT transaction_id, received_at, uploaded_at FROM {}
        WHERE sha256 = %s
    """).format(upload_table()), (digest,))
    return cur.fetchone()


def enqueue_image(cur, transaction_id, digest, received_at, content_type, image):
    cur.execute(sql.SQL("""
        INSERT INTO {} (transaction_id, sha256, received_at, content_type, image)
        VALUES (%s, %s, %s, %s, %s)
    """).format(upload_table()), (transaction_id, digest, received_at, content_type, image))


@lru_cache(maxsize=1)
def blob_container():
    from azure.identity import DefaultAzureCredential
    from azure.storage.blob import ContainerClient

    if not re.fullmatch(r"[a-z0-9]{3,24}", settings.receipt_blob_account or ""):
        raise ValueError("Invalid receipt Blob storage account name")
    return ContainerClient(
        account_url=f"https://{settings.receipt_blob_account}.blob.core.windows.net",
        container_name=settings.receipt_blob_container,
        credential=DefaultAzureCredential(),
        connection_timeout=5,
        read_timeout=20,
        retry_total=0,
    )


def upload_image(transaction_id, digest, content_type, image):
    from azure.core.exceptions import ResourceExistsError
    from azure.storage.blob import ContentSettings

    key = "/".join((*ledger_parts(), str(transaction_id), digest))
    blob = blob_container().get_blob_client(key)
    try:
        blob.upload_blob(
            image,
            overwrite=False,
            metadata={"sha256": digest},
            content_settings=ContentSettings(content_type=content_type),
        )
    except ResourceExistsError:
        # A previous attempt may have uploaded the blob before recording success.
        props = blob.get_blob_properties()
        if props.size != len(image) or (props.metadata or {}).get("sha256") != digest:
            raise


def deliver_next_image():
    queue = upload_table()
    with get_connection() as conn, conn.cursor() as cur:
        cur.execute(sql.SQL("""
            SELECT transaction_id, sha256, content_type, image FROM {}
            WHERE uploaded_at IS NULL AND retry_at <= now()
            ORDER BY retry_at, transaction_id LIMIT 1 FOR UPDATE SKIP LOCKED
        """).format(queue))
        row = cur.fetchone()
        if row is None:
            return False
        transaction_id, digest, content_type, image = row
        try:
            upload_image(transaction_id, digest, content_type, bytes(image))
        except Exception as exc:
            logger.warning("Receipt image %s pending after %s", transaction_id, type(exc).__name__)
            cur.execute(sql.SQL("""
                UPDATE {} SET attempts = attempts + 1,
                    retry_at = clock_timestamp() + interval '10 seconds' * (1 << least(attempts, 8))
                WHERE transaction_id = %s
            """).format(queue), (transaction_id,))
        else:
            if settings.business_files_enabled and ledger_parts() == ("public", "transactions_live"):
                key = "/".join((*ledger_parts(), str(transaction_id), digest))
                cur.execute("""INSERT INTO public.transaction_attachments
                    (business_id, transaction_id, file_name, content_type, size_bytes, object_key)
                    SELECT business_id,id,%s,%s,%s,%s FROM public.transactions_live
                    WHERE id=%s AND business_id IS NOT NULL ON CONFLICT (object_key) DO NOTHING""",
                    (f"receipt-{transaction_id}", content_type, len(image), key, transaction_id))
            cur.execute(sql.SQL("""
                UPDATE {} SET uploaded_at = clock_timestamp(), image = NULL
                WHERE transaction_id = %s
            """).format(queue), (transaction_id,))
    return True


def deliver_next_file():
    from azure.core.exceptions import ResourceNotFoundError

    with get_connection() as conn, conn.cursor() as cur:
        cur.execute("""SELECT object_key,payload,action FROM mg_private.file_jobs WHERE retry_at <= now()
            ORDER BY retry_at,object_key LIMIT 1 FOR UPDATE SKIP LOCKED""")
        row = cur.fetchone()
        if row is None:
            return False
        key, payload, action = row
        try:
            blob = blob_container().get_blob_client(key)
            if action == "upload":
                blob.upload_blob(bytes(payload), overwrite=True)
            else:
                try:
                    blob.delete_blob()
                except ResourceNotFoundError:
                    pass
        except Exception as exc:
            logger.warning("File delivery pending after %s", type(exc).__name__)
            cur.execute("""UPDATE mg_private.file_jobs SET attempts=attempts+1,
                retry_at=now()+interval '10 seconds'*(1 << least(attempts,8)) WHERE object_key=%s""",(key,))
        else:
            cur.execute("DELETE FROM mg_private.file_jobs WHERE object_key=%s",(key,))
        return True


async def run_worker(stop):
    while not stop.is_set():
        try:
            delivered = await asyncio.to_thread(deliver_next_image)
            if settings.business_files_enabled:
                delivered = await asyncio.to_thread(deliver_next_file) or delivered
            if delivered:
                continue
        except Exception as exc:
            logger.error("Receipt image queue unavailable (%s)", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=5)
        except asyncio.TimeoutError:
            pass


@asynccontextmanager
async def receipt_image_lifespan(app):
    if not settings.receipt_blob_account:
        yield
        return
    stop = asyncio.Event()
    task = asyncio.create_task(run_worker(stop))
    try:
        yield
    finally:
        stop.set()
        await task
