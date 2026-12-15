from datetime import datetime, timezone
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from psycopg2 import sql
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .config import settings
from .db import get_connection
from .services.receipt_images import enqueue_image, existing_upload, ledger_parts
from .services.receipts import (
    OCRError,
    call_azure_ocr,
    normalize_transaction,
    receipt_classifier,
    redirect_receipt,
)


logger = logging.getLogger(__name__)
router = APIRouter()


def save_receipt(data, image, content_type):
    archive = bool(settings.receipt_blob_account)
    table = ledger_parts() if archive else settings.require_transactions_table()
    with get_connection() as conn, conn.cursor() as cur:
        if archive:
            digest = hashlib.sha256(image).hexdigest()
            existing = existing_upload(cur, digest)
            if existing:
                transaction_id, received_at, uploaded_at = existing
                if settings.receipt_business_id:
                    cur.execute(sql.SQL("SELECT 1 FROM {} WHERE id=%s AND business_id=%s")
                                .format(sql.Identifier(*table)), (transaction_id, settings.receipt_business_id))
                    if not cur.fetchone():
                        raise HTTPException(409, "Receipt ownership requires review")
                data["created_at"] = received_at
                return {
                    "transaction_id": transaction_id,
                    "image_upload_status": "stored" if uploaded_at else "pending",
                }

        ownership_columns = sql.SQL("")
        ownership_values = sql.SQL("")
        if settings.receipt_business_id:
            ownership_columns = sql.SQL("business_id, source,")
            ownership_values = sql.SQL("{}, 'apple_shortcuts',").format(sql.Literal(settings.receipt_business_id))
        insert = sql.SQL("""
            INSERT INTO {} (
                {} date_of_transaction, receiver_name, receiver_bank, message,
                transaction_number, sent_from, utr, receiver_phone_number,
                amount, upi_method, confidence, created_at
            ) VALUES (
                {} %(date_of_transaction)s, %(receiver_name)s, %(receiver_bank)s, %(message)s,
                %(transaction_number)s, %(sent_from)s, %(utr)s, %(receiver_phone_number)s,
                %(amount)s, %(upi_method)s, %(confidence)s, %(created_at)s
            )
        """).format(sql.Identifier(*table), ownership_columns, ownership_values)
        if archive:
            insert += sql.SQL(" RETURNING id")
        cur.execute(insert, data)
        if archive:
            transaction_id = cur.fetchone()[0]
            enqueue_image(cur, transaction_id, digest, data["created_at"], content_type, image)
            return {"transaction_id": transaction_id, "image_upload_status": "pending"}
    return {}


def verify_api_key(x_api_key: str | None = Header(default=None)) -> None:
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing",
        )

    try:
        expected_key = settings.require_api_key()
    except RuntimeError:
        logger.exception("API key is not configured")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Server authentication is not configured",
        ) from None

    if not secrets.compare_digest(x_api_key, expected_key):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )


@router.post("/", dependencies=[Depends(verify_api_key)])
def health_check():
    return {"message": "APP IS LIVE"}


@router.post(
    "/extract-receipt",
    dependencies=[Depends(verify_api_key)],
    openapi_extra={
        "requestBody": {
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["image"],
                        "properties": {"image": {"type": "string", "format": "binary"}},
                    }
                },
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}},
            }
        }
    },
)
async def extract_receipt(request: Request):
    content_type = request.headers.get("content-type", "").lower()
    if content_type.startswith("multipart/form-data"):
        async with request.form() as form:
            upload = form.get("image") or form.get("file")
            if not isinstance(upload, UploadFile):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Multipart upload must include a file field named 'image' (or 'file')",
                )
            image = await upload.read()
            content_type = upload.content_type or ""
    else:
        image = await request.body()

    if not image:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No image uploaded",
        )

    if len(image) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image upload is too large",
        )
    try:
        azure_json = call_azure_ocr(image)
        # print(azure_json, "JSON")
        if not azure_json or "analyzeResult" not in azure_json:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Invalid OCR response",
            )

        receipt_type = receipt_classifier(azure_json)
        if receipt_type == "unknown":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Invalid receipt",
            )

        parser = redirect_receipt(azure_json, receipt_type)
        result = parser.parse()
        normalized_tx = normalize_transaction(result)
        normalized_tx["created_at"] = datetime.now(timezone.utc)
        media_type = content_type.partition(";")[0].strip().lower()
        if media_type not in {"image/jpeg", "image/png", "image/gif", "image/webp",
                              "image/tiff", "image/bmp", "image/heic", "image/heif"}:
            media_type = "application/octet-stream"
        image_info = await run_in_threadpool(save_receipt, normalized_tx, image, media_type)

        return {
            "message": "Receipt data extracted and stored successfully",
            "data": normalized_tx,
            "confidence": result.get("confidence", 1),
            **image_info,
        }
    except HTTPException:
        raise
    except OCRError as exc:
        logger.exception("Azure OCR request failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except RuntimeError as exc:
        logger.exception("Server configuration error")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Failed to extract receipt")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Receipt extraction failed",
        ) from exc
