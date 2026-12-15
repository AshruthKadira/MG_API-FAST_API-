from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, File, Form, HTTPException, Query, Response, UploadFile
from psycopg2 import sql

from ...core.business_access import business_cursor
from ..directories.router import User
from ....config import settings
from ....services.receipt_images import blob_container

router = APIRouter(prefix="/api/v1/businesses/{business_id}/files", tags=["files"])
Kind = Literal["documents", "transaction_attachments"]


@router.get("/{kind}")
def list_files(business_id: UUID, kind: Kind, user_id: User, limit: Annotated[int, Query(ge=1,le=100)] = 25,
               offset: Annotated[int, Query(ge=0)] = 0):
    with business_cursor(business_id, user_id) as cursor:
        cursor.execute(sql.SQL("SELECT * FROM {} WHERE business_id=%s ORDER BY created_at DESC,id LIMIT %s OFFSET %s")
                       .format(sql.Identifier("public",kind)), (str(business_id),limit,offset))
        return cursor.fetchall()


@router.post("/{kind}", status_code=201)
def upload(business_id: UUID, kind: Kind, user_id: User, file: Annotated[UploadFile, File()],
           document_type: Annotated[str, Form(min_length=1,max_length=200)] = "supporting",
           transaction_id: Annotated[int | None, Form()] = None,
           project_id: Annotated[UUID | None, Form()] = None, client_id: Annotated[UUID | None, Form()] = None):
    with business_cursor(business_id, user_id) as cursor:
        if not settings.receipt_blob_account or not settings.business_files_enabled:
            raise HTTPException(503, "File storage is not configured")
        payload = file.file.read(settings.max_upload_bytes + 1)
        if not payload or len(payload) > settings.max_upload_bytes:
            raise HTTPException(422, "Invalid file size")
        key = f"business/{business_id}/{kind}/{uuid4()}"
        values = dict(business_id=str(business_id), file_name=(file.filename or "document")[:255],
                      size_bytes=len(payload), content_type=file.content_type or "application/octet-stream", object_key=key)
        if kind == "documents":
            values.update(document_type=document_type, project_id=str(project_id) if project_id else None,
                          client_id=str(client_id) if client_id else None)
        elif transaction_id is None:
            raise HTTPException(422, "Transaction required")
        else:
            values["transaction_id"] = transaction_id
        cursor.execute(sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(sql.Identifier("public",kind),
            sql.SQL(", ").join(map(sql.Identifier,values)), sql.SQL(", ").join(sql.Placeholder() for _ in values)),
            tuple(values.values()))
        row = cursor.fetchone()
        cursor.execute("INSERT INTO mg_private.file_jobs (object_key,payload,action) VALUES (%s,%s,'upload')", (key,payload))
        return row


def lookup(cursor, kind, business_id, file_id):
    cursor.execute(sql.SQL("SELECT * FROM {} WHERE business_id=%s AND id=%s FOR UPDATE")
                   .format(sql.Identifier("public",kind)), (str(business_id),str(file_id)))
    row = cursor.fetchone()
    if not row:
        raise HTTPException(404, "File not found")
    return row


@router.get("/{kind}/{file_id}")
def download(business_id: UUID, kind: Kind, file_id: UUID, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        row = lookup(cursor, kind, business_id, file_id)
        cursor.execute("SELECT payload FROM mg_private.file_jobs WHERE object_key=%s", (row["object_key"],))
        pending = cursor.fetchone()
        if pending:
            data = bytes(pending["payload"])
        else:
            try:
                data = blob_container().download_blob(row["object_key"]).readall()
            except Exception:
                raise HTTPException(503, "File storage unavailable") from None
        return Response(data, media_type="application/octet-stream", headers={"Content-Disposition":"attachment",
                        "Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"})


@router.delete("/{kind}/{file_id}", status_code=204)
def remove(business_id: UUID, kind: Kind, file_id: UUID, user_id: User):
    with business_cursor(business_id, user_id) as cursor:
        row = lookup(cursor,kind,business_id,file_id)
        if kind == "transaction_attachments" and row["object_key"].startswith("public/transactions_live/"):
            raise HTTPException(409, "The original receipt is retained with the transaction")
        cursor.execute(sql.SQL("DELETE FROM {} WHERE business_id=%s AND id=%s").format(sql.Identifier("public",kind)),
                       (str(business_id),str(file_id)))
        cursor.execute("""INSERT INTO mg_private.file_jobs (object_key,action) VALUES (%s,'delete')
            ON CONFLICT (object_key) DO UPDATE SET action='delete', payload=NULL, attempts=0, retry_at=now()""",
            (row["object_key"],))
    return Response(status_code=204)
